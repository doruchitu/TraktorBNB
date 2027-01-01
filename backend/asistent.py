from typing import List, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import entities
from auth import get_current_user, get_db
from cautare_coduri import raspunde

router = APIRouter(prefix="/asistent", tags=["Asistent"])


class Mesaj(BaseModel):
    rol: Literal["utilizator", "asistent"]
    text: str = Field(min_length=1, max_length=4000)


class ChatIn(BaseModel):
    mesaje: List[Mesaj] = Field(min_length=1, max_length=20)


class Sursa(BaseModel):
    manual: str
    pagina: int


class ChatOut(BaseModel):
    raspuns: str
    surse: List[Sursa]


@router.post("/chat", response_model=ChatOut)
def chat(
    date: ChatIn,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user),
):
    intrebari = [m.text for m in date.mesaje if m.rol == "utilizator"]
    raspuns, randuri = raspunde(db, intrebari)
    surse = sorted({(r.manual, r.pagina) for r in randuri})
    return ChatOut(
        raspuns=raspuns,
        surse=[Sursa(manual=manual, pagina=pagina) for manual, pagina in surse],
    )
