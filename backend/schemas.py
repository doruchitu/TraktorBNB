from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator, model_validator
from typing import Optional, List, Annotated
from datetime import datetime, date as DateType

TextScurt = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Telefon = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9 .\-]{10,20}$")]

# USER
class UserCreate(BaseModel):
    nume: TextScurt
    prenume: TextScurt
    telefon: Telefon

class UserOut(BaseModel):
    id: int
    nume: str
    prenume: str
    email: str
    telefon: str
    created_at: datetime

    class Config:
        from_attributes = True

class UserPublicOut(BaseModel):  
    id: int
    nume: str
    prenume: str

    class Config:
        from_attributes = True

class UserContactOut(UserPublicOut):
    email: Optional[str] = None
    telefon: Optional[str] = None

# MACHINERY
class MachineryCreate(BaseModel):
    marca: TextScurt
    model: TextScurt
    putere_cp: Optional[int] = Field(default=None, gt=0, le=2000)
    judet: TextScurt
    pret_zi: float = Field(gt=0, le=100000)
    descriere: str = Field(default="", max_length=2000)
    imagine_url: str = Field(default="", max_length=500, pattern=r"^(https://.+)?$")
    data_disponibil_de: Optional[DateType] = None
    data_disponibil_pana: Optional[DateType] = None

    @field_validator("data_disponibil_pana")
    @classmethod
    def verifica_perioada(cls, pana, info):
        de = info.data.get("data_disponibil_de")
        if de and pana and pana < de:
            raise ValueError("Data de final este înaintea celei de început")
        return pana

class MachineryOut(BaseModel):
    id: int
    marca: str
    model: str
    putere_cp: Optional[int]
    judet: str
    pret_zi: float
    descriere: str
    imagine_url: str
    disponibil: bool
    created_at: datetime
    data_disponibil_de: Optional[DateType]
    data_disponibil_pana: Optional[DateType]
    owner: UserPublicOut  

    class Config:
        from_attributes = True

class MachineryWithOwnerContactOut(MachineryOut):  
    owner: UserContactOut

    class Config:
        from_attributes = True


# BOOKING
class BookingCreate(BaseModel):
    utilaj_id: int
    data_start: datetime
    data_end: datetime

STATUSURI_CU_CONTACT = ("approved", "completed")

class BookingOut(BaseModel):
    id: int
    status: str
    data_start: datetime
    data_end: datetime
    created_at: datetime
    utilaj: MachineryWithOwnerContactOut
    client: UserContactOut

    @model_validator(mode="after")
    def ascunde_contactul(self):
        if self.status not in STATUSURI_CU_CONTACT:
            for persoana in (self.client, self.utilaj.owner):
                persoana.email = None
                persoana.telefon = None
        return self

    class Config:
        from_attributes = True

# TOKEN (pentru login)
class Token(BaseModel):
    access_token: str
    token_type: str

# review
class ReviewCreate(BaseModel):
    booking_id: int
    rating: int = Field(ge=1, le=5)
    comentariu: str | None = Field(default=None, max_length=1000)

class ReviewOut(BaseModel):
    id: int
    rating: int
    comentariu: str | None
    created_at: datetime
    client: UserPublicOut 

    class Config:
        from_attributes = True