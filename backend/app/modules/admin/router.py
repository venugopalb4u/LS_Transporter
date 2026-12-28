"""The office: approve vehicles, contacts, villages, service charges and dues."""
import secrets
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ...core.db import get_db
from ...core.deps import admin, audit, commit
from ...core.fields import Language, Mobile, Name, Pin, Short
from ...core.security import hash_secret
from ..bookings.models import Booking, LedgerEntry
from ..bookings.router import NewBooking, create_booking, view
from ..fleet.models import Vehicle, VehicleType
from ..geo.router import Point
from ..fleet.router import (Busy, Slot, VehicleEdit, VehicleNew, balance, change_day, fill, free_vehicles, type_view,
                            vehicle_view, village_view)
from ..messages.models import Message
from ..messages.service import configured
from ..users.models import User, Village
from ..users.removal import GONE_MOBILE, GONE_VEHICLE, delete_account

router = APIRouter(prefix="/admin", dependencies=[Depends(admin)])


class Status(BaseModel):
    status: str = Field(pattern="^(approved|blocked)$")


class NewPin(BaseModel):
    pin: Pin


class Active(BaseModel):
    is_active: bool


class NewVillage(BaseModel):
    name_en: Name
    name_te: Short = Field("", max_length=80)
    name_hi: Short = Field("", max_length=80)
    mandal: Short = Field("", max_length=80)
    district: Short = Field("", max_length=80)


class Charge(BaseModel):
    service_pct: float = Field(ge=0, le=30)


class Payment(BaseModel):
    amount: int = Field(gt=0, le=1000000)
    note: Short = Field("", max_length=100)


def get(db: Session, model, row_id: int, message: str):
    row = db.get(model, row_id) if 0 < row_id < 2**31 else None
    if not row:
        raise HTTPException(404, message)
    return row


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    count = lambda *where, of: db.scalar(select(func.count()).select_from(of).where(*where))
    return {
        "users": count(~User.mobile.startswith(GONE_MOBILE), of=User),
        "vehicles": count(Vehicle.status == "approved", of=Vehicle),
        "pending": count(Vehicle.status == "pending", of=Vehicle),
        "bookings": count(of=Booking),
        "completed": count(Booking.status == "completed", of=Booking),
        "charges": db.scalar(select(func.coalesce(func.sum(Booking.service_charge), 0))),
        "dues": db.scalar(select(func.coalesce(func.sum(LedgerEntry.amount), 0))),
    }


@router.get("/vehicles")
def vehicles(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Vehicle, User, Village, VehicleType).join(User, User.id == Vehicle.owner_id)
        .join(Village, Village.id == Vehicle.village_id).join(VehicleType, VehicleType.id == Vehicle.type_id)
        .where(~Vehicle.reg_no.startswith(GONE_VEHICLE))
        .order_by((Vehicle.status != "pending"), Vehicle.id.desc()).limit(300)).all()
    return [{"id": v.id, "reg_no": v.reg_no, "title": v.title, "rate": v.rate, "status": v.status,
             "owner": u.full_name, "mobile": u.mobile, "village": village_view(place), "type": type_view(kind)}
            for v, u, place, kind in rows]


# For an owner who phones: their rate, whether they take bookings, and the dates they are busy
@router.get("/vehicles/{vehicle_id}")
def vehicle_details(vehicle_id: int, db: Session = Depends(get_db)):
    return vehicle_view(db, get(db, Vehicle, vehicle_id, "Vehicle not found"))


@router.patch("/vehicles/{vehicle_id}")
def edit_vehicle(vehicle_id: int, data: VehicleEdit, user: User = Depends(admin), db: Session = Depends(get_db)):
    vehicle = get(db, Vehicle, vehicle_id, "Vehicle not found")
    before = f"{vehicle.rate}/{vehicle.min_fare}"
    fill(db, vehicle, data)
    audit(db, "vehicle.edited_by_office", user,
          f"{vehicle.reg_no} rate {before} to {vehicle.rate}/{vehicle.min_fare} taking {vehicle.is_available}")
    db.commit()
    return vehicle_view(db, vehicle)


@router.post("/vehicles/{vehicle_id}/busy")
def vehicle_busy(vehicle_id: int, data: Busy, user: User = Depends(admin), db: Session = Depends(get_db)):
    vehicle = get(db, Vehicle, vehicle_id, "Vehicle not found")
    audit(db, "date.closed_by_office" if data.busy else "date.opened_by_office", user, f"{vehicle.reg_no} {data.day}")
    return change_day(db, vehicle, data)


@router.post("/vehicles/{vehicle_id}/status")
def set_status(vehicle_id: int, data: Status, user: User = Depends(admin), db: Session = Depends(get_db)):
    vehicle = get(db, Vehicle, vehicle_id, "Vehicle not found")
    vehicle.status = data.status
    audit(db, f"vehicle.{data.status}", user, vehicle.reg_no)
    db.commit()
    return {"ok": True}


@router.get("/users")
def users(q: str = "", db: Session = Depends(get_db)):
    query = (select(User, Village).outerjoin(Village, Village.id == User.village_id)
             .where(~User.mobile.startswith(GONE_MOBILE)).order_by(User.full_name).limit(100))
    if q.strip():
        term = q.strip()[:50]
        query = query.where(or_(User.full_name.icontains(term, autoescape=True), User.mobile.contains(term, autoescape=True),
                                Village.name_en.icontains(term, autoescape=True)))
    return [{"id": u.id, "full_name": u.full_name, "mobile": u.mobile, "address": u.address, "landmark": u.landmark,
             "is_active": u.is_active, "is_admin": u.is_admin, "village": village_view(v) if v else None}
            for u, v in db.execute(query).all()]


def member(db: Session, user_id: int) -> User:
    person = get(db, User, user_id, "Person not found")
    if person.mobile.startswith(GONE_MOBILE):
        raise HTTPException(404, "Person not found")
    if person.is_admin:
        raise HTTPException(400, "Use reset-admin-password.cmd for the admin")
    return person


@router.post("/users/{user_id}/pin")
def reset_pin(user_id: int, data: NewPin, user: User = Depends(admin), db: Session = Depends(get_db)):
    person = member(db, user_id)
    person.pin_hash, person.failed_attempts, person.locked_until = hash_secret(data.pin), 0, None
    audit(db, "pin.reset", user, person.mobile)
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/active")
def set_active(user_id: int, data: Active, user: User = Depends(admin), db: Session = Depends(get_db)):
    person = member(db, user_id)
    person.is_active = data.is_active
    audit(db, "user.active" if data.is_active else "user.stopped", user, person.mobile)
    db.commit()
    return {"ok": True}


# for someone who asks by phone; the office confirms who is calling first
@router.post("/users/{user_id}/delete")
def delete_user(user_id: int, user: User = Depends(admin), db: Session = Depends(get_db)):
    delete_account(db, user_id, user)
    return {"ok": True}


@router.post("/villages")
def add_village(data: NewVillage, db: Session = Depends(get_db)):
    village = Village(**data.model_dump())
    db.add(village)
    commit(db, "This village is already added")
    return village_view(village)


@router.post("/villages/{village_id}/location")
def place_village(village_id: int, data: Point, db: Session = Depends(get_db)):
    village = get(db, Village, village_id, "Village not found")
    village.lat, village.lng = data.lat, data.lng
    db.commit()
    return village_view(village)


@router.patch("/vehicle-types/{type_id}")
def set_charge(type_id: int, data: Charge, user: User = Depends(admin), db: Session = Depends(get_db)):
    kind = get(db, VehicleType, type_id, "Vehicle not found")
    kind.service_pct = round(data.service_pct, 1)
    audit(db, "charge.changed", user, f"{kind.code} {kind.service_pct}")
    db.commit()
    return type_view(kind)


@router.get("/bookings")
def bookings(user: User = Depends(admin), db: Session = Depends(get_db)):
    waiting = Booking.status.in_(("requested", "accepted", "started"))  # open jobs first, so none drops off the list
    rows = db.scalars(select(Booking).order_by(waiting.desc(), Booking.id.desc()).limit(100))
    return [view(db, b, user) for b in rows]


@router.get("/dues")
def dues(db: Session = Depends(get_db)):
    total = func.sum(LedgerEntry.amount)
    rows = db.execute(select(User, total).join(LedgerEntry, LedgerEntry.owner_id == User.id)
                      .group_by(User.id).having(total != 0).order_by(total.desc())).all()
    return [{"owner_id": u.id, "name": u.full_name, "mobile": u.mobile, "balance": amount} for u, amount in rows]


@router.post("/dues/{owner_id}/payment")
def payment(owner_id: int, data: Payment, user: User = Depends(admin), db: Session = Depends(get_db)):
    owner = get(db, User, owner_id, "Person not found")
    db.get(User, owner.id, with_for_update=True)
    if data.amount > balance(db, owner.id):
        raise HTTPException(400, "This is more than the amount pending")
    db.add(LedgerEntry(owner_id=owner.id, amount=-data.amount, note=data.note))
    audit(db, "dues.received", user, f"{owner.mobile} {data.amount}")
    db.commit()
    return {"balance": balance(db, owner.id)}


class Person(BaseModel):
    """Someone the office is writing down. The extra details are asked only when they are not yet registered."""
    mobile: Mobile
    full_name: Name | None = None
    village_id: int | None = None
    language: Language = "te"
    address: Short = ""
    landmark: Short = ""
    whatsapp_ok: bool = False


class PhoneBooking(Person, NewBooking):
    pass


class NewOwner(Person):
    vehicle: VehicleNew
    approve: bool = False  # the office has seen the documents


def find_or_add(db: Session, data: Person, village_id: int | None) -> User:
    """A new person gets an account with a PIN nobody knows; the office sets one if they want to sign in.
    Nothing is committed here: if the rest of the request fails, no account is left behind."""
    person = db.scalar(select(User).where(User.mobile == data.mobile))
    if person:
        if person.is_admin or not person.is_active:
            raise HTTPException(400, "This account cannot be used here")
        return person
    if not data.full_name:
        raise HTTPException(400, "Enter the person's name")
    if not (village_id and 0 < village_id < 2**31 and db.get(Village, village_id)):
        raise HTTPException(400, "Choose your village")
    person = User(mobile=data.mobile, pin_hash=hash_secret(secrets.token_urlsafe(24)), village_id=village_id,
                  **data.model_dump(include={"full_name", "language", "address", "landmark", "whatsapp_ok"}))
    db.add(person)
    db.flush()
    return person


@router.get("/caller")
def caller(mobile: Mobile, db: Session = Depends(get_db)):
    person = db.scalar(select(User).where(User.mobile == mobile))
    if not person:
        return {"mobile": mobile, "person": None}
    village = db.get(Village, person.village_id) if person.village_id else None
    return {"mobile": mobile, "person": {"full_name": person.full_name, "village_id": person.village_id,
                                         "village": village_view(village) if village else None,
                                         "whatsapp_ok": person.whatsapp_ok}}


@router.get("/free-vehicles")
def free(day: date, slot: Slot, village_id: int, mobile: Mobile, type_id: int | None = None, category: str | None = None,
         db: Session = Depends(get_db)):
    own = db.scalar(select(User.id).where(User.mobile == mobile))
    return free_vehicles(db, day, slot, village_id, own, type_id, category)


@router.post("/bookings")
def phone_booking(data: PhoneBooking, tasks: BackgroundTasks, user: User = Depends(admin), db: Session = Depends(get_db)):
    """The office books for someone who phoned."""
    person = find_or_add(db, data, data.village_id)
    return view(db, create_booking(db, tasks, person, data, booked_by=user), user)


@router.post("/owners")
def register_owner(data: NewOwner, user: User = Depends(admin), db: Session = Depends(get_db)):
    """An owner without a smartphone, and one of their vehicles. A new owner lives in the vehicle's village."""
    if not (0 < data.vehicle.type_id < 2**31 and db.get(VehicleType, data.vehicle.type_id)):
        raise HTTPException(400, "Choose the type of vehicle")
    person = find_or_add(db, data, data.vehicle.village_id)
    vehicle = Vehicle(owner_id=person.id, type_id=data.vehicle.type_id, reg_no=data.vehicle.reg_no,
                      status="approved" if data.approve else "pending")
    fill(db, vehicle, data.vehicle)
    db.add(vehicle)
    audit(db, "vehicle.by_office", user, f"{data.vehicle.reg_no} for {person.mobile} {vehicle.status}")
    commit(db, "This registration number is already added")
    return {"vehicle_id": vehicle.id, "status": vehicle.status}


@router.get("/messages")
def messages(db: Session = Depends(get_db)):
    """Those still to be handled first, newest first."""
    waiting = Message.status.in_(("manual", "failed", "queued"))
    rows = db.execute(select(Message, User).join(User, User.id == Message.user_id)
                      .order_by(waiting.desc(), Message.id.desc()).limit(100)).all()
    return {"automatic": configured(), "items": [
        {"id": m.id, "booking_id": m.booking_id, "name": u.full_name, "mobile": u.mobile, "body": m.body,
         "status": m.status, "error": m.error, "whatsapp_ok": u.whatsapp_ok, "at": m.created_at} for m, u in rows]}


@router.post("/messages/{message_id}/done")
def message_done(message_id: int, db: Session = Depends(get_db)):
    message = get(db, Message, message_id, "Message not found")
    message.status = "done"
    db.commit()
    return {"ok": True}
