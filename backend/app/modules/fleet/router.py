"""Villages, vehicle types, an owner's vehicles and finding a free one."""
import re
from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core.db import get_db
from ...core.deps import audit, commit, current_user
from ...core.fields import Mobile, Short
from ..bookings.models import Booking, LedgerEntry
from ..users.models import User, Village
from .models import BusyDay, Vehicle, VehicleType

router = APIRouter()

SLOTS = ("morning", "afternoon", "evening", "full")
Slot = Annotated[str, Field(pattern="^(morning|afternoon|evening|full)$")]
ACTIVE = ("accepted", "started")


def today() -> date:
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def check_day(day: date) -> date:
    if not today() <= day <= today() + timedelta(days=90):
        raise HTTPException(400, "Choose a date within the next 90 days")
    return day


def _reg_no(value: str) -> str:
    value = re.sub(r"[\s-]", "", value).upper()
    if not re.fullmatch(r"[A-Z0-9]{6,15}", value):
        raise ValueError("Enter the vehicle registration number")
    return value


class VehicleEdit(BaseModel):
    village_id: int
    title: Short = Field("", max_length=80)
    rate: int = Field(ge=1, le=100000)
    min_fare: int = Field(0, ge=0, le=100000)
    capacity: int = Field(1, ge=1, le=20)
    driver_name: Short = Field("", max_length=80)
    driver_mobile: Mobile | None = None
    is_available: bool = True


class VehicleNew(VehicleEdit):
    type_id: int
    reg_no: Annotated[str, AfterValidator(_reg_no)]


class Busy(BaseModel):
    day: date
    busy: bool


def type_view(t: VehicleType) -> dict:
    return {"id": t.id, "code": t.code, "category": t.category, "unit": t.unit, "name_en": t.name_en,
            "name_te": t.name_te, "name_hi": t.name_hi, "service_pct": float(t.service_pct)}


def village_view(v: Village) -> dict:
    return {k: getattr(v, k) for k in ("id", "name_en", "name_te", "name_hi", "mandal", "district", "lat", "lng")}


def balance(db: Session, owner_id: int) -> int:
    return db.scalar(select(func.coalesce(func.sum(LedgerEntry.amount), 0)).where(LedgerEntry.owner_id == owner_id))


def overlapping(slot: str) -> tuple[str, ...]:
    return SLOTS if slot == "full" else (slot, "full")


def is_free(db: Session, vehicle: Vehicle, day: date, slot: str) -> bool:
    """A booking takes the whole vehicle for that time."""
    if db.scalar(select(BusyDay.id).where(BusyDay.vehicle_id == vehicle.id, BusyDay.day == day)):
        return False
    return not db.scalar(select(Booking.id).where(
        Booking.vehicle_id == vehicle.id, Booking.day == day,
        Booking.slot.in_(overlapping(slot)), Booking.status.in_(ACTIVE)).limit(1))


@router.get("/villages")
def villages(db: Session = Depends(get_db)):
    return [village_view(v) for v in db.scalars(select(Village).order_by(Village.name_en))]


@router.get("/vehicle-types")
def vehicle_types(db: Session = Depends(get_db)):
    return [type_view(t) for t in db.scalars(select(VehicleType).order_by(VehicleType.id))]


def free_vehicles(db: Session, day: date, slot: str, village_id: int | None, not_owner: int | None,
                  type_id: int | None = None, category: str | None = None) -> list[dict]:
    """Free vehicles of one type or one category, nearest first: the same village, then the same mandal."""
    check_day(day)
    home = db.get(Village, village_id) if village_id and 0 < village_id < 2**31 else None
    query = (select(Vehicle, Village, User).join(Village, Village.id == Vehicle.village_id)
             .join(User, User.id == Vehicle.owner_id).join(VehicleType, VehicleType.id == Vehicle.type_id)
             .where(Vehicle.status == "approved", Vehicle.is_available, User.is_active))
    if type_id is not None:
        query = query.where(Vehicle.type_id == (type_id if 0 < type_id < 2**31 else 0))
    else:
        query = query.where(VehicleType.category == (category or ""))
    if not_owner:
        query = query.where(Vehicle.owner_id != not_owner)

    def distance(village: Village) -> int:
        if home and village.id == home.id:
            return 0
        return 1 if home and home.mandal and village.mandal == home.mandal else 2

    found = [{"id": vehicle.id, "type_id": vehicle.type_id, "title": vehicle.title, "owner": owner.full_name,
              "rate": vehicle.rate, "min_fare": vehicle.min_fare, "capacity": vehicle.capacity,
              "village": village_view(village), "near": distance(village)}
             for vehicle, village, owner in db.execute(query).all() if is_free(db, vehicle, day, slot)]
    return sorted(found, key=lambda v: (v["near"], v["rate"]))


@router.get("/vehicles/search")
def search(day: date, slot: Slot, type_id: int | None = None, category: str | None = None,
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    """No phone numbers until a booking is accepted."""
    return free_vehicles(db, day, slot, user.village_id, user.id, type_id, category)


def vehicle_view(db: Session, v: Vehicle) -> dict:
    busy = db.scalars(select(BusyDay.day).where(BusyDay.vehicle_id == v.id, BusyDay.day >= today()).order_by(BusyDay.day))
    return {**{k: getattr(v, k) for k in ("id", "type_id", "village_id", "reg_no", "title", "rate", "min_fare", "capacity",
                                          "driver_name", "driver_mobile", "status", "is_available")},
            "busy_days": [d.isoformat() for d in busy]}


def own_vehicle(db: Session, vehicle_id: int, user: User) -> Vehicle:
    vehicle = db.get(Vehicle, vehicle_id) if 0 < vehicle_id < 2**31 else None
    if not vehicle or vehicle.owner_id != user.id:
        raise HTTPException(404, "Vehicle not found")
    return vehicle


def fill(db: Session, vehicle: Vehicle, data: VehicleEdit) -> None:
    if not (0 < data.village_id < 2**31 and db.get(Village, data.village_id)):
        raise HTTPException(400, "Choose your village")
    for key in ("village_id", "title", "rate", "min_fare", "capacity", "driver_name", "is_available"):
        setattr(vehicle, key, getattr(data, key))
    vehicle.driver_mobile = data.driver_mobile or ""


@router.get("/my/vehicles")
def my_vehicles(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = db.scalars(select(Vehicle).where(Vehicle.owner_id == user.id).order_by(Vehicle.id))
    return [vehicle_view(db, v) for v in mine]


@router.post("/my/vehicles")
def add_vehicle(data: VehicleNew, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not (0 < data.type_id < 2**31 and db.get(VehicleType, data.type_id)):
        raise HTTPException(400, "Choose the type of vehicle")
    vehicle = Vehicle(owner_id=user.id, type_id=data.type_id, reg_no=data.reg_no)
    fill(db, vehicle, data)
    db.add(vehicle)
    audit(db, "vehicle.added", user, data.reg_no)
    commit(db, "This registration number is already added")
    return vehicle_view(db, vehicle)


@router.patch("/my/vehicles/{vehicle_id}")
def edit_vehicle(vehicle_id: int, data: VehicleEdit, user: User = Depends(current_user), db: Session = Depends(get_db)):
    vehicle = own_vehicle(db, vehicle_id, user)
    fill(db, vehicle, data)
    db.commit()
    return vehicle_view(db, vehicle)


def change_day(db: Session, vehicle: Vehicle, data: Busy) -> dict:
    """Closes or opens a date. Closing does not cancel bookings already accepted, so their number is returned."""
    row = db.scalar(select(BusyDay).where(BusyDay.vehicle_id == vehicle.id, BusyDay.day == data.day))
    if data.busy and not row:
        check_day(data.day)
        db.add(BusyDay(vehicle_id=vehicle.id, day=data.day))
    elif not data.busy and row:
        db.delete(row)
    commit(db, "That date is already closed")
    booked = db.scalar(select(func.count()).select_from(Booking).where(
        Booking.vehicle_id == vehicle.id, Booking.day == data.day, Booking.status.in_(ACTIVE))) if data.busy else 0
    return {**vehicle_view(db, vehicle), "booked": booked}


@router.post("/my/vehicles/{vehicle_id}/busy")
def set_busy(vehicle_id: int, data: Busy, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return change_day(db, own_vehicle(db, vehicle_id, user), data)


@router.get("/my/ledger")
def my_ledger(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(LedgerEntry).where(LedgerEntry.owner_id == user.id).order_by(LedgerEntry.id.desc()).limit(50))
    return {"balance": balance(db, user.id),
            "entries": [{"id": r.id, "amount": r.amount, "booking_id": r.booking_id, "note": r.note, "at": r.at} for r in rows]}
