from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Boolean, Text, Date
from sqlalchemy.orm import relationship
from database import Base
import datetime
from sqlalchemy.dialects.postgresql import ARRAY

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    nume = Column(String, nullable=False)
    prenume = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    telefon = Column(String)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    utilaje_proprii = relationship("Machinery", back_populates="owner")
    rezervari_facute = relationship("Booking", back_populates="client")


class Machinery(Base):
    __tablename__ = "machinery"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    marca = Column(String, nullable=False)
    model = Column(String, nullable=False)
    putere_cp = Column(Integer)
    judet = Column(String, index=True)
    pret_zi = Column(Float, nullable=False)        
    descriere = Column(Text, default="")           
    imagine_url = Column(String, default="")       
    disponibil = Column(Boolean, default=True)    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    data_disponibil_de = Column(Date, nullable=True)    
    data_disponibil_pana = Column(Date, nullable=True)  

    owner = relationship("User", back_populates="utilaje_proprii")
    rezervari = relationship("Booking", back_populates="utilaj")
    reviews = relationship("Review", back_populates="utilaj")


class BookingStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    EXPIRED = "expired"


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    utilaj_id = Column(Integer, ForeignKey("machinery.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    data_start = Column(DateTime, nullable=False)
    data_end = Column(DateTime, nullable=False)
    status = Column(String, default=BookingStatus.PENDING)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)  # ✅ nou

    utilaj = relationship("Machinery", back_populates="rezervari")
    client = relationship("User", back_populates="rezervari_facute")


class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True, index=True)
    utilaj_id = Column(Integer, ForeignKey("machinery.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, unique=True)
    rating = Column(Integer, nullable=False)
    comentariu = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    utilaj = relationship("Machinery", back_populates="reviews")
    client = relationship("User")

class ErrorCode(Base):
    __tablename__ = "error_codes"

    id = Column(Integer, primary_key=True)
    marca = Column(String, nullable=False)
    tip_utilaj = Column(String, nullable=False)
    modele = Column(ARRAY(Text), nullable=False)
    unitate = Column(String)
    sistem = Column(String)
    cod = Column(String, nullable=False)
    prioritate = Column(String)
    descriere = Column(Text, nullable=False)
    cauza = Column(Text)
    efect = Column(Text)
    actiune = Column(Text)
    referinta = Column(Text)
    manual = Column(String, nullable=False)
    pagina = Column(Integer, nullable=False)