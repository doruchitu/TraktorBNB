import os

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

router = APIRouter(prefix="/contact", tags=["Contact"])

RESEND_URL = "https://api.resend.com/emails"
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL")


class ContactMessage(BaseModel):
    nume: str = Field(min_length=1, max_length=100, pattern=r"^[^\r\n]+$")
    email: EmailStr
    mesaj: str = Field(min_length=1, max_length=5000)


@router.post("/")
def trimite_mesaj(data: ContactMessage):
    if not RESEND_API_KEY or not CONTACT_EMAIL:
        raise HTTPException(status_code=500, detail="Serviciul de email nu este configurat")

    email = {
        "from": "TraktorShare <onboarding@resend.dev>",
        "to": [CONTACT_EMAIL],
        "reply_to": data.email,
        "subject": f"Mesaj nou de la {data.nume} - TraktorShare Contact",
        "text": f"Nume: {data.nume}\nEmail: {data.email}\n\nMesaj:\n{data.mesaj}",
    }

    try:
        raspuns = requests.post(
            RESEND_URL,
            json=email,
            headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
            timeout=10,
        )
        raspuns.raise_for_status()
    except requests.RequestException as eroare:
        print(f"Eroare Resend: {eroare}")
        raise HTTPException(status_code=502, detail="Eroare la trimiterea mesajului. Încearcă din nou.")

    return {"message": "Mesaj trimis cu succes"}
