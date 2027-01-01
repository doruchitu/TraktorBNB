from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, date, time, timedelta, timezone
from zoneinfo import ZoneInfo
from database import SessionLocal
import entities, schemas
from auth import get_current_user
from sqlalchemy import or_

router = APIRouter(prefix="/bookings", tags=["Bookings"])
DURATA_MAXIMA_ZILE = 30
ORE_EXPIRARE_PENDING = 48

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _ro_tz():
    try:
        return ZoneInfo("Europe/Bucharest")
    except Exception:
        return timezone(timedelta(hours=2))

def _today_ro() -> date:
    return datetime.now(_ro_tz()).date()

def _to_ro_date(dt: datetime) -> date:
    if dt.tzinfo is not None:
        return dt.astimezone(_ro_tz()).date()
    return dt.date()

def actualizeaza_statusuri(db: Session = Depends(get_db)):
    azi = datetime.combine(_today_ro(), time.min)
    limita_pending = datetime.utcnow() - timedelta(hours=ORE_EXPIRARE_PENDING)

    db.query(entities.Booking).filter(
        entities.Booking.status == entities.BookingStatus.PENDING,
        or_(
            entities.Booking.created_at < limita_pending,
            entities.Booking.data_start < azi,
        ),
    ).update({"status": entities.BookingStatus.EXPIRED}, synchronize_session=False)

    db.query(entities.Booking).filter(
        entities.Booking.status == entities.BookingStatus.APPROVED,
        entities.Booking.data_end < azi,
    ).update({"status": entities.BookingStatus.COMPLETED}, synchronize_session=False)

    db.commit()


@router.post("/", response_model=schemas.BookingOut)
def create_booking(
    booking: schemas.BookingCreate,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    utilaj = (
        db.query(entities.Machinery)
        .filter(entities.Machinery.id == booking.utilaj_id)
        .with_for_update()
        .first()
    )
    if not utilaj:
        raise HTTPException(status_code=404, detail="Utilajul nu a fost găsit")
    if not utilaj.disponibil:
        raise HTTPException(status_code=400, detail="Utilajul nu este disponibil")
    if utilaj.owner_id == current_user.id:
        raise HTTPException(status_code=400, detail="Nu îți poți rezerva propriul utilaj")

    start_date = _to_ro_date(booking.data_start)
    end_date = _to_ro_date(booking.data_end)

    if end_date < start_date:
        raise HTTPException(status_code=400, detail="Data de sfârșit nu poate fi înainte de data de început.")

    if (end_date - start_date).days + 1 > DURATA_MAXIMA_ZILE:
        raise HTTPException(status_code=400, detail=f"O rezervare poate avea cel mult {DURATA_MAXIMA_ZILE} de zile.")
    
    if start_date < _today_ro():
        raise HTTPException(status_code=400, detail="Nu poți face o rezervare în trecut.")
    
    if utilaj.data_disponibil_de and start_date < utilaj.data_disponibil_de:
        raise HTTPException(status_code=400, detail=f"Utilajul este disponibil începând cu {utilaj.data_disponibil_de}.")
    
    if utilaj.data_disponibil_pana and end_date > utilaj.data_disponibil_pana:
        raise HTTPException(status_code=400, detail=f"Utilajul este disponibil până la {utilaj.data_disponibil_pana}.")

    start_dt = datetime.combine(start_date, time.min)
    end_dt_inclusive = datetime.combine(end_date, time(23, 59, 59, 999999))

    conflict = db.query(entities.Booking).filter(
        entities.Booking.utilaj_id == booking.utilaj_id,
        entities.Booking.status.in_([
            entities.BookingStatus.PENDING,
            entities.BookingStatus.APPROVED,
        ]),
        entities.Booking.data_start <= end_dt_inclusive,
        entities.Booking.data_end >= start_dt,
    ).first()
    if conflict:
        raise HTTPException(
            status_code=409,
            detail="Intervalul selectat se suprapune cu o altă rezervare existentă."
        )

    new_booking = entities.Booking(
        utilaj_id=booking.utilaj_id,
        client_id=current_user.id,
        data_start=start_dt,
        data_end=datetime.combine(end_date, time.min),
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return new_booking


@router.get("/my", response_model=List[schemas.BookingOut])
def get_my_bookings(
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    return db.query(entities.Booking).filter(entities.Booking.client_id == current_user.id).all()


@router.get("/incoming", response_model=List[schemas.BookingOut])
def get_incoming_bookings(
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    return db.query(entities.Booking)\
        .join(entities.Machinery)\
        .filter(entities.Machinery.owner_id == current_user.id)\
        .all()


@router.put("/{booking_id}/approve")
def approve_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    booking = (
        db.query(entities.Booking)
        .filter(entities.Booking.id == booking_id)
        .with_for_update()
        .first()
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Rezervarea nu a fost găsită")
    if booking.utilaj.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Nu ai permisiunea să aprobi această rezervare")
    if booking.status != entities.BookingStatus.PENDING:
        raise HTTPException(status_code=400, detail=f"Nu poți aproba o rezervare cu statusul '{booking.status}'.")

    start_dt = datetime.combine(booking.data_start.date(), time.min)
    end_dt_inclusive = datetime.combine(booking.data_end.date(), time(23, 59, 59, 999999))
    conflict = db.query(entities.Booking).filter(
        entities.Booking.utilaj_id == booking.utilaj_id,
        entities.Booking.id != booking.id,
        entities.Booking.status == entities.BookingStatus.APPROVED,
        entities.Booking.data_start <= end_dt_inclusive,
        entities.Booking.data_end >= start_dt,
    ).first()
    if conflict:
        raise HTTPException(
            status_code=409,
            detail="Există deja o rezervare aprobată care se suprapune cu acest interval."
        )

    booking.status = entities.BookingStatus.APPROVED
    db.commit()
    return {"message": "Rezervare aprobată"}


@router.put("/{booking_id}/reject")
def reject_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    booking = (
        db.query(entities.Booking)
        .filter(entities.Booking.id == booking_id)
        .with_for_update()
        .first()
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Rezervarea nu a fost găsită")
    if booking.utilaj.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Nu ai permisiunea să respingi această rezervare")
    if booking.status != entities.BookingStatus.PENDING:
        raise HTTPException(status_code=400, detail=f"Nu poți respinge o rezervare cu statusul '{booking.status}'.")

    booking.status = entities.BookingStatus.REJECTED
    db.commit()
    return {"message": "Rezervare respinsă"}


@router.put("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: entities.User = Depends(get_current_user)
):
    booking = (
        db.query(entities.Booking)
        .filter(entities.Booking.id == booking_id)
        .with_for_update()
        .first()
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Rezervarea nu a fost găsită")
    if booking.client_id != current_user.id:
        raise HTTPException(status_code=403, detail="Nu ai permisiunea să anulezi această rezervare")
    if booking.status not in [entities.BookingStatus.PENDING, entities.BookingStatus.APPROVED]:
        raise HTTPException(status_code=400, detail=f"Nu poți anula o rezervare cu statusul '{booking.status}'.")

    booking.status = entities.BookingStatus.CANCELLED
    db.commit()
    return {"message": "Rezervare anulată"}


@router.get("/ocupate/{utilaj_id}")
def get_zile_ocupate(utilaj_id: int, db: Session = Depends(get_db)):
    bookings = db.query(entities.Booking).filter(
        entities.Booking.utilaj_id == utilaj_id,
        entities.Booking.status.in_([
            entities.BookingStatus.PENDING,
            entities.BookingStatus.APPROVED,
        ])
    ).all()

    zile_ocupate = set()
    for booking in bookings:
        current = booking.data_start.date()
        while current <= booking.data_end.date():
            zile_ocupate.add(str(current))
            current += timedelta(days=1)

    return {"zile_ocupate": sorted(zile_ocupate)}