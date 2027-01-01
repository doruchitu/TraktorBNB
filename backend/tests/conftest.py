import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Alegem baza de test ÎNAINTE de a importa aplicația
load_dotenv(BACKEND_DIR / ".env")
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    pytest.exit("TEST_DATABASE_URL lipsește. Testele nu pornesc.", returncode=1)

if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    pytest.exit("Numele bazei de test trebuie să se termine în _test.", returncode=1)

os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Abia acum importăm aplicația
from fastapi.testclient import TestClient
from database import Base, SessionLocal, engine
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


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer test_token"}