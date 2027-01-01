from entities import User

DATE_USER = {"nume": "Ion", "prenume": "Pop", "telefon": "0712345678"}


def test_atomicitate_user_invalid(client, db_session, auth_headers):
    response = client.post("/users/", json={"nume": "Ion"}, headers=auth_headers("invalid@test.com"))

    assert response.status_code == 422
    assert db_session.query(User).count() == 0


def test_consistenta_email_unic(client, db_session, auth_headers):
    headers = auth_headers("unic@test.com")
    client.post("/users/", json=DATE_USER, headers=headers)
    client.post("/users/", json=DATE_USER, headers=headers)

    assert db_session.query(User).filter(User.email == "unic@test.com").count() == 1


def test_al_doilea_user_nu_suprascrie_primul(client, db_session, auth_headers):
    headers = auth_headers("existent@test.com")
    client.post("/users/", json=DATE_USER, headers=headers)
    client.post("/users/", json={**DATE_USER, "nume": "Alt"}, headers=headers)

    user = db_session.query(User).filter(User.email == "existent@test.com").first()
    assert user.nume == "Ion"


def test_durabilitate_date_salvate(client, db_session, auth_headers):
    client.post("/users/", json=DATE_USER, headers=auth_headers("persistent@test.com"))

    user = db_session.query(User).filter(User.email == "persistent@test.com").first()
    assert user is not None
    assert user.nume == "Ion"
