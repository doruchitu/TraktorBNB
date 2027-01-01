import pytest

UTILAJ = {"marca": "Fendt", "model": "724", "judet": "Cluj", "pret_zi": 450}


@pytest.mark.parametrize("camp, valoare", [
    ("marca", "   "),
    ("pret_zi", 0),
    ("pret_zi", -10),
    ("putere_cp", 0),
    ("descriere", None),
    ("imagine_url", "javascript:alert(1)"),
])
def test_utilaj_invalid(client, creeaza_user, auth_headers, camp, valoare):
    creeaza_user("ion@test.com")
    response = client.post("/machinery/", json={**UTILAJ, camp: valoare}, headers=auth_headers("ion@test.com"))
    assert response.status_code == 422
    assert response.json()["detail"] == f"Date invalide: {camp}."


def test_perioada_inversata(client, creeaza_user, auth_headers):
    creeaza_user("ion@test.com")
    perioada = {"data_disponibil_de": "2027-06-10", "data_disponibil_pana": "2027-06-01"}
    response = client.post("/machinery/", json={**UTILAJ, **perioada}, headers=auth_headers("ion@test.com"))
    assert response.status_code == 422


def test_utilaj_valid(client, creeaza_user, auth_headers):
    creeaza_user("ion@test.com")
    response = client.post("/machinery/", json=UTILAJ, headers=auth_headers("ion@test.com"))
    assert response.status_code == 200


@pytest.mark.parametrize("telefon, cod", [
    ("0712345678", 200), ("+40 712 345 678", 200), ("123", 422), ("abcdefghij", 422),
])
def test_telefon(client, auth_headers, telefon, cod):
    date_user = {"nume": "Ion", "prenume": "Pop", "telefon": telefon}
    response = client.post("/users/", json=date_user, headers=auth_headers("ion@test.com"))
    assert response.status_code == cod
