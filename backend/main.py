import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine
from auth import get_db, get_current_user, oauth2_scheme, verify_firebase_token
from routers import machinery, bookings, contract, public_stats, contact_message, reviews, asistent
import entities, schemas
from routers.bookings import actualizeaza_statusuri
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

entities.Base.metadata.create_all(bind=engine)

app = FastAPI(title="TraktorShare")

@app.exception_handler(RequestValidationError)
def eroare_validare(request, exc):
    campuri = sorted({str(eroare["loc"][-1]) for eroare in exc.errors()})
    return JSONResponse(status_code=422, content={"detail": f"Date invalide: {', '.join(campuri)}."})

ORIGINI_PERMISE = [
    origine.strip().rstrip("/")
    for origine in os.getenv("FRONTEND_URLS", "http://localhost:5173").split(",")
    if origine.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINI_PERMISE,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(machinery.router, dependencies=[Depends(actualizeaza_statusuri)])
app.include_router(bookings.router, dependencies=[Depends(actualizeaza_statusuri)])
app.include_router(contract.router, dependencies=[Depends(actualizeaza_statusuri)])
app.include_router(public_stats.router)
app.include_router(contact_message.router)
app.include_router(reviews.router, dependencies=[Depends(actualizeaza_statusuri)])
app.include_router(asistent.router)


@app.get("/")
def health_check():
    return {"status": "online"}


@app.post("/users/", response_model=schemas.UserOut)
def create_user(
    user: schemas.UserCreate,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    payload = verify_firebase_token(token)
    email = payload.get("email")
    if not email:
        raise HTTPException(status_code=401, detail="Token Firebase invalid")

    db_user = db.query(entities.User).filter(entities.User.email == email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email deja folosit")

    new_user = entities.User(
        nume=user.nume,
        prenume=user.prenume,
        email=email,
        telefon=user.telefon,
        password_hash="firebase_auth",  # placeholder ca să respecte NOT NULL fără migrare DB
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/users/me")
def get_my_profile(current_user: entities.User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "nume": current_user.nume,
        "prenume": current_user.prenume,
        "email": current_user.email,
        "telefon": current_user.telefon,
    }