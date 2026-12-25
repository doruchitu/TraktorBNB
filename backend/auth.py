from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import jwt
import requests
from database import SessionLocal
import entities
import time

SECRET_KEY = "traktorbnb-secret-key-schimba-in-productie"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24
FIREBASE_PROJECT_ID = "traktorbnb"
FIREBASE_KEYS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
FIREBASE_ISSUER = f"https://securetoken.google.com/{FIREBASE_PROJECT_ID}"
_firebase_keys_cache = {"keys": {}, "expires_at": 0.0, "fetched_at": 0.0}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def _get_firebase_keys() -> dict:
    now = time.time()
    if _firebase_keys_cache["keys"] and now < _firebase_keys_cache["expires_at"]:
        return _firebase_keys_cache["keys"]

    try:
        res = requests.get(FIREBASE_KEYS_URL, timeout=5)
        res.raise_for_status()
        keys = res.json()
    except requests.RequestException:
        if _firebase_keys_cache["keys"]:
            return _firebase_keys_cache["keys"]
        raise HTTPException(status_code=503, detail="Serviciul de autentificare este temporar indisponibil")

    ttl = 3600
    cache_control = res.headers.get("Cache-Control", "")
    for part in cache_control.split(","):
        part = part.strip()
        if part.startswith("max-age="):
            try:
                ttl = int(part.split("=", 1)[1])
            except ValueError:
                pass
            break

    _firebase_keys_cache["keys"] = keys
    _firebase_keys_cache["expires_at"] = now + max(ttl, 60)
    _firebase_keys_cache["fetched_at"] = now
    return keys

def verify_firebase_token(token: str) -> dict:
    try:
        keys = _get_firebase_keys()
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")

        if kid not in keys and (time.time() - _firebase_keys_cache["fetched_at"]) > 60:
            _firebase_keys_cache["expires_at"] = 0.0
            keys = _get_firebase_keys()
        if kid not in keys:
            raise HTTPException(status_code=401, detail="Token invalid")

        payload = jwt.decode(
            token,
            keys[kid],
            algorithms=["RS256"],
            audience=FIREBASE_PROJECT_ID,
            issuer=FIREBASE_ISSUER,
        )
        return payload
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Token Firebase invalid sau expirat")

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> entities.User:
    payload = verify_firebase_token(token)
    email = payload.get("email")
    
    if not email:
        raise HTTPException(status_code=401, detail="Token invalid")
    
    user = db.query(entities.User).filter(entities.User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Utilizator negăsit în baza de date")
    return user