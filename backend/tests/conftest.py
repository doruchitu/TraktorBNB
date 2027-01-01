import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# 1. Alegem baza de test ÎNAINTE de a importa ceva din aplicație
load_dotenv(BACKEND_DIR / ".env")
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    pytest.exit("TEST_DATABASE_URL lipsește. Testele nu pornesc.", returncode=1)

if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    pytest.exit("Numele bazei de test trebuie să se termine în _test.", returncode=1)

os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# 2. Abia acum importăm aplicația
from fastapi import HTTPException
from fastapi.testclient import TestClient
import auth
import main
from database import Base, SessionLocal, engine
from entities import Machinery, User
from main import app


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def fake_verify_token(token):
    # În teste, tokenul este chiar emailul utilizatorului
    if "@" not in token:
        raise HTTPException(status_code=401, detail="Token invalid")
    return {"email": token}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth, "verify_firebase_token", fake_verify_token)
    monkeypatch.setattr(main, "verify_firebase_token", fake_verify_token)
    return TestClient(app)


@pytest.fixture
def auth_headers():
    def headers(email):
        return {"Authorization": f"Bearer {email}"}
    return headers


@pytest.fixture
def creeaza_user(db_session):
    def creeaza(email):
        user = User(nume="Ion", prenume="Pop", email=email, telefon="0712345678", password_hash="hash")
        db_session.add(user)
        db_session.commit()
        return user
    return creeaza


@pytest.fixture
def utilaj(db_session, creeaza_user):
    proprietar = creeaza_user("proprietar@test.com")
    utilaj = Machinery(
        owner_id=proprietar.id, marca="Fendt", model="724", judet="Cluj",
        pret_zi=450.0, descriere="", imagine_url="",
    )
    db_session.add(utilaj)
    db_session.commit()
    return utilaj
