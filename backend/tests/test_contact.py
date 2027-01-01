import pytest
import requests
from routers import contact_message

MESAJ = {"nume": "Ion", "email": "ion@gmail.com", "mesaj": "Salut!"}


class RaspunsFals:
    def __init__(self, status_code):
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


@pytest.fixture
def resend(monkeypatch):
    # Testele nu trimit emailuri reale, doar rețin ce s-ar fi trimis
    monkeypatch.setattr(contact_message, "RESEND_API_KEY", "cheie-test")
    monkeypatch.setattr(contact_message, "CONTACT_EMAIL", "admin@gmail.com")
    trimise = []

    def configureaza(status_code):
        def post_fals(url, json, headers, timeout):
            trimise.append(json)
            return RaspunsFals(status_code)
        monkeypatch.setattr(contact_message.requests, "post", post_fals)
        return trimise
    return configureaza


def test_mesaj_trimis(client, resend):
    trimise = resend(200)
    assert client.post("/contact/", json=MESAJ).status_code == 200
    assert trimise[0]["to"] == ["admin@gmail.com"]
    assert trimise[0]["reply_to"] == "ion@gmail.com"
    assert "Salut!" in trimise[0]["text"]


def test_eroare_serviciu_email(client, resend):
    resend(403)
    assert client.post("/contact/", json=MESAJ).status_code == 502


def test_nume_pe_mai_multe_randuri(client, resend):
    trimise = resend(200)
    assert client.post("/contact/", json={**MESAJ, "nume": "Ion\nBcc: x@y.ro"}).status_code == 422
    assert trimise == []
