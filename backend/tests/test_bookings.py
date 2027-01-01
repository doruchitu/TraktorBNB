from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from threading import Barrier
from time import sleep

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from entities import Booking
from main import app

AZI = datetime.combine(date.today(), time.min)


def cerere(utilaj_id, start, zile):
    data_start = AZI + timedelta(days=start)
    return {
        "utilaj_id": utilaj_id,
        "data_start": data_start.isoformat(),
        "data_end": (data_start + timedelta(days=zile - 1)).isoformat(),
    }


@pytest.fixture
def rezervare(db_session, creeaza_user, utilaj):
    fermier = creeaza_user("client@test.com")

    def creeaza(status, start, end, ore_de_la_creare=0):
        booking = Booking(
            utilaj_id=utilaj.id, client_id=fermier.id, status=status,
            data_start=AZI + timedelta(days=start), data_end=AZI + timedelta(days=end),
            created_at=datetime.utcnow() - timedelta(hours=ore_de_la_creare),
        )
        db_session.add(booking)
        db_session.commit()
        return booking.id
    return creeaza


@pytest.mark.parametrize("zile, cod", [(30, 200), (31, 400)])
def test_durata_maxima(client, creeaza_user, utilaj, auth_headers, zile, cod):
    creeaza_user("client@test.com")
    response = client.post("/bookings/", json=cerere(utilaj.id, 10, zile), headers=auth_headers("client@test.com"))
    assert response.status_code == cod


@pytest.mark.parametrize("status, start, end, ore, asteptat", [
    ("pending", 10, 12, 47, "pending"),
    ("pending", 10, 12, 49, "expired"),
    ("pending", -3, 2, 1, "expired"),
    ("approved", -3, 2, 1, "approved"),
    ("approved", -5, -3, 1, "completed"),
])
def test_statusuri_actualizate(client, rezervare, auth_headers, status, start, end, ore, asteptat):
    rezervare(status, start, end, ore)
    response = client.get("/bookings/my", headers=auth_headers("client@test.com"))
    assert response.json()[0]["status"] == asteptat


def test_contract_dupa_finalizare(client, rezervare, auth_headers):
    booking_id = rezervare("approved", -5, -3)
    response = client.get(f"/contract/{booking_id}", headers=auth_headers("client@test.com"))
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"


def test_recenzie_dupa_finalizare(client, rezervare, auth_headers):
    booking_id = rezervare("approved", -5, -3)
    response = client.post(
        "/reviews/", json={"booking_id": booking_id, "rating": 5}, headers=auth_headers("client@test.com")
    )
    assert response.status_code == 200


@pytest.mark.parametrize("status, vizibil", [
    ("pending", False), ("rejected", False), ("cancelled", False), ("approved", True),
])
def test_contact_vizibil_doar_dupa_aprobare(client, rezervare, auth_headers, status, vizibil):
    rezervare(status, 10, 12)

    al_clientului = client.get("/bookings/my", headers=auth_headers("client@test.com")).json()[0]
    al_proprietarului = client.get("/bookings/incoming", headers=auth_headers("proprietar@test.com")).json()[0]

    for persoana in (al_clientului["utilaj"]["owner"], al_proprietarului["client"]):
        assert (persoana["email"] is not None) == vizibil
        assert (persoana["telefon"] is not None) == vizibil


@pytest.fixture
def salvare_lenta():
    # Pauză între verificarea suprapunerii și salvare, ca cererile să se intersecteze sigur
    def asteapta(mapper, connection, target):
        sleep(0.3)

    event.listen(Booking, "before_insert", asteapta)
    yield
    event.remove(Booking, "before_insert", asteapta)


def test_rezervari_concurente(client, salvare_lenta, db_session, creeaza_user, utilaj, auth_headers):
    emailuri = [f"client{i}@test.com" for i in range(5)]
    for email in emailuri:
        creeaza_user(email)
    date_cerere = cerere(utilaj.id, 10, 3)
    bariera = Barrier(len(emailuri))

    def rezerva(email):
        bariera.wait()
        return TestClient(app).post("/bookings/", json=date_cerere, headers=auth_headers(email)).status_code

    with ThreadPoolExecutor(max_workers=len(emailuri)) as executor:
        coduri = list(executor.map(rezerva, emailuri))

    assert sorted(coduri) == [200, 409, 409, 409, 409]
    assert db_session.query(Booking).count() == 1
