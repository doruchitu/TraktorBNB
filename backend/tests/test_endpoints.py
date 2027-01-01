
# USERS
def test_health_check(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "online"}

DATE_USER = {"nume": "Ion", "prenume": "Popescu", "telefon": "0712345678"}

def test_create_user_success(client, auth_headers):
    response = client.post("/users/", json=DATE_USER, headers=auth_headers("ion@test.com"))
    assert response.status_code == 200
    assert response.json()["email"] == "ion@test.com"
    assert "password_hash" not in response.json()

def test_create_user_fara_token(client):
    response = client.post("/users/", json=DATE_USER)
    assert response.status_code == 401

def test_create_user_email_duplicat(client, auth_headers):
    headers = auth_headers("duplicat@test.com")
    client.post("/users/", json=DATE_USER, headers=headers)
    response = client.post("/users/", json=DATE_USER, headers=headers)
    assert response.status_code == 400
    assert "Email deja folosit" in response.json()["detail"]

def test_create_user_campuri_lipsa(client, auth_headers):
    response = client.post("/users/", json={"nume": "Ion"}, headers=auth_headers("ion@test.com"))
    assert response.status_code == 422

# MACHINERY
def test_get_machinery_lista_goala(client):
    response = client.get("/machinery/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_machinery_inexistent(client):
    response = client.get("/machinery/99999")
    assert response.status_code == 404

def test_adauga_machinery_fara_auth(client):
    response = client.post("/machinery/", json={
        "marca": "John Deere", "model": "6130R",
        "judet": "Cluj", "pret_zi": 450.0,
        "descriere": "", "imagine_url": ""
    })
    assert response.status_code == 401

# BOOKINGS
def test_rezervare_fara_auth(client):
    response = client.post("/bookings/", json={
        "utilaj_id": 1,
        "data_start": "2026-06-01T00:00:00",
        "data_end": "2026-06-05T00:00:00",
    })
    assert response.status_code == 401

def test_zile_ocupate_utilaj_inexistent(client):
    response = client.get("/bookings/ocupate/99999")
    assert response.status_code == 200
    assert response.json()["zile_ocupate"] == []

# CONTRACT
def test_contract_fara_auth(client):
    response = client.get("/contract/1")
    assert response.status_code == 401

def test_contract_rezervare_inexistenta(client):
    response = client.get("/contract/99999")
    assert response.status_code == 401

# STATISTICI
def test_statistici(client):
    response = client.get("/stats/")
    assert response.status_code == 200
    assert response.json() == {"total_utilaje": 0, "total_useri": 0}