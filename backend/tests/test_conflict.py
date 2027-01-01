from datetime import date, datetime, time, timedelta

import pytest
from entities import Booking

START = datetime.combine(date.today() + timedelta(days=10), time.min)


def zi(numar):
    return str((START + timedelta(days=numar)).date())


@pytest.fixture
def zile_ocupate(client, db_session, creeaza_user, utilaj):
    def obtine(status):
        fermier = creeaza_user("client@test.com")
        db_session.add(Booking(
            utilaj_id=utilaj.id, client_id=fermier.id,
            data_start=START, data_end=START + timedelta(days=4), status=status,
        ))
        db_session.commit()
        return client.get(f"/bookings/ocupate/{utilaj.id}").json()["zile_ocupate"]
    return obtine


@pytest.mark.parametrize("status", ["pending", "approved"])
def test_rezervarea_activa_blocheaza_zilele(zile_ocupate, status):
    assert zile_ocupate(status) == [zi(0), zi(1), zi(2), zi(3), zi(4)]


@pytest.mark.parametrize("status", ["rejected", "cancelled", "expired"])
def test_rezervarea_inactiva_nu_blocheaza_zilele(zile_ocupate, status):
    assert zile_ocupate(status) == []
