"""Booking a vehicle and following the trip. Only the customer, the vehicle's owner and the admin can see one.
The admin (the office) can also answer and finish a job for an owner who has no smartphone."""
import secrets
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ...core.config import settings
from ...core.db import get_db
from ...core.deps import audit, current_user
from ...core.fields import Short
from ...core.ratelimit import limit
from ..fleet.models import Vehicle, VehicleType
from ..fleet.router import ACTIVE, Slot, balance, check_day, is_free, today, type_view, village_view
from ..geo.router import Point, measure
from ..messages.models import Message
from ..messages.service import notify
from ..users.models import User, Village
from .models import Booking, LedgerEntry

router = APIRouter()


class NewBooking(BaseModel):
    vehicle_id: int
    day: date
    slot: Slot
    # hours or acres for farm work; a trip priced by distance sends the two places instead
    quantity: Decimal | None = Field(None, gt=0, le=500, decimal_places=1)
    from_point: Point | None = None
    to_point: Point | None = None
    pickup: Short = Field(min_length=3)
    drop_place: Short = ""


class Start(BaseModel):
    code: str


class Complete(BaseModel):
    quantity: Decimal = Field(gt=0, le=500, decimal_places=1)


class Paid(BaseModel):
    method: str = Field(pattern="^(cash|upi)$")


class Location(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


def rupees(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), ROUND_HALF_UP))


def view(db: Session, b: Booking, user: User) -> dict:
    vehicle = db.get(Vehicle, b.vehicle_id)
    customer, owner = db.get(User, b.customer_id), db.get(User, vehicle.owner_id)
    shared = user.is_admin or b.status in (*ACTIVE, "completed")

    def person(p: User, mobile: str = "") -> dict:
        return {"name": p.full_name, "mobile": (mobile or p.mobile) if shared else None}

    return {
        "id": b.id, "status": b.status, "day": b.day.isoformat(), "slot": b.slot, "quantity": float(b.quantity),
        "unit": b.unit, "rate": b.rate, "estimate": b.estimate, "amount": b.amount, "pickup": b.pickup,
        "drop_place": b.drop_place, "pay_method": b.pay_method, "min_fare": b.min_fare, "approximate": b.approximate,
        "from_point": {"lat": b.from_lat, "lng": b.from_lng} if b.from_lat is not None else None,
        "to_point": {"lat": b.to_lat, "lng": b.to_lng} if b.to_lat is not None else None,
        "service_charge": b.service_charge if user.id == owner.id or user.is_admin else None,
        "type": type_view(db.get(VehicleType, vehicle.type_id)), "reg_no": vehicle.reg_no, "title": vehicle.title,
        "customer": person(customer), "owner": person(owner),
        "driver": {"name": vehicle.driver_name, "mobile": vehicle.driver_mobile if shared else None} if vehicle.driver_name else None,
        "village": village_view(db.get(Village, customer.village_id)) if customer.village_id else None,
        # the customer reads this code to the driver when the vehicle arrives
        # for a phone booking the office reads it out to the caller
        "start_code": b.start_code if b.status == "accepted" and (user.id == b.customer_id or (user.is_admin and b.booked_by)) else None,
        "by_office": b.booked_by is not None,
        "location": {"lat": b.lat, "lng": b.lng, "at": b.located_at} if b.status in ACTIVE and b.lat is not None else None,
        "is_customer": user.id == b.customer_id, "is_owner": user.id == owner.id,
    }


def find(db: Session, booking_id: int, user: User, who: str = "any") -> Booking:
    """The booking, locked until commit. To anyone it does not concern, it does not exist."""
    booking = db.get(Booking, booking_id, with_for_update=True) if 0 < booking_id < 2**31 else None
    if booking:
        is_owner = db.get(Vehicle, booking.vehicle_id).owner_id == user.id
        is_customer = booking.customer_id == user.id
        allowed = {"owner": is_owner, "manage": is_owner or user.is_admin, "customer": is_customer, "any": is_owner or is_customer or user.is_admin}[who]
        if allowed:
            return booking
    raise HTTPException(404, "Booking not found")


def expect(booking: Booking, *statuses: str) -> None:
    if booking.status not in statuses:
        raise HTTPException(409, "This booking has changed. Please look again")


def create_booking(db: Session, tasks: BackgroundTasks, customer: User, data: NewBooking, booked_by: User | None = None) -> Booking:
    check_day(data.day)
    vehicle = db.get(Vehicle, data.vehicle_id, with_for_update=True) if 0 < data.vehicle_id < 2**31 else None
    if not vehicle or vehicle.status != "approved" or not vehicle.is_available or not db.get(User, vehicle.owner_id).is_active:
        raise HTTPException(409, "This vehicle is not available now")
    if vehicle.owner_id == customer.id:
        raise HTTPException(400, "You cannot book your own vehicle")
    kind = db.get(VehicleType, vehicle.type_id)
    trip = {}
    if kind.unit == "km":
        if not (data.from_point and data.to_point and data.drop_place):
            raise HTTPException(400, "Choose where from and where to")
        found = measure(data.from_point, data.to_point)  # measured here, never taken from the phone
        quantity = Decimal(str(found["km"]))
        estimate = max(rupees(vehicle.rate * quantity), vehicle.min_fare)
        trip = {"min_fare": vehicle.min_fare, "approximate": found["approximate"],
                "from_lat": data.from_point.lat, "from_lng": data.from_point.lng,
                "to_lat": data.to_point.lat, "to_lng": data.to_point.lng}
    else:
        quantity = data.quantity
        if not quantity:
            raise HTTPException(400, "Enter the hours or acres")
        estimate = rupees(vehicle.rate * quantity)
    if not is_free(db, vehicle, data.day, data.slot):
        raise HTTPException(409, "This vehicle is already taken at that time")
    if db.scalar(select(Booking.id).where(
            Booking.customer_id == customer.id, Booking.vehicle_id == vehicle.id, Booking.day == data.day,
            Booking.slot == data.slot, Booking.status.in_(("requested", *ACTIVE)))):
        raise HTTPException(409, "You have already booked this vehicle for that time")
    booking = Booking(customer_id=customer.id, booked_by=booked_by.id if booked_by else None, vehicle_id=vehicle.id, day=data.day, slot=data.slot,
                      quantity=quantity, unit=kind.unit, rate=vehicle.rate, service_pct=kind.service_pct,
                      estimate=estimate, **trip, pickup=data.pickup, drop_place=data.drop_place,
                      start_code=f"{secrets.randbelow(10000):04d}")
    db.add(booking)
    db.flush()
    notify(db, tasks, "request", booking, db.get(User, vehicle.owner_id))
    if booked_by:
        notify(db, tasks, "booked", booking, customer)
        audit(db, "booking.by_office", booked_by, str(booking.id))
    db.commit()
    return booking


@router.post("/bookings", dependencies=[Depends(limit("booking", 30, 3600))])
def book(data: NewBooking, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return view(db, create_booking(db, tasks, user, data), user)


@router.get("/bookings")
def my_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Booking).where(Booking.customer_id == user.id).order_by(Booking.id.desc()).limit(50))
    return [view(db, b, user) for b in rows]


@router.get("/jobs")
def my_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Booking).join(Vehicle, Vehicle.id == Booking.vehicle_id)
                      .where(Vehicle.owner_id == user.id).order_by(Booking.id.desc()).limit(50))
    return [view(db, b, user) for b in rows]


def acted(db: Session, booking: Booking, user: User, action: str) -> int:
    """Records who did it, and returns the owner's id. When the office answers for the owner,
    the request message still waiting for that owner is closed."""
    owner_id = db.get(Vehicle, booking.vehicle_id).owner_id
    for_owner = user.id != owner_id
    if for_owner:
        db.execute(update(Message).where(Message.booking_id == booking.id, Message.user_id == owner_id,
                                         Message.event == "request", Message.status.in_(("manual", "failed")))
                   .values(status="done"))
    audit(db, f"booking.{action}", user, f"{booking.id} for owner {owner_id}" if for_owner else str(booking.id))
    return owner_id


@router.post("/bookings/{booking_id}/accept")
def accept(booking_id: int, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    booking = find(db, booking_id, user, "manage")
    expect(booking, "requested")
    # Locking the vehicle makes two quick accepts wait for each other
    vehicle = db.get(Vehicle, booking.vehicle_id, with_for_update=True)
    if vehicle.status != "approved":
        raise HTTPException(409, "This vehicle is not approved now")
    if balance(db, vehicle.owner_id) >= settings.dues_limit:
        raise HTTPException(409, "Please pay the pending service charge to accept new jobs")
    if booking.day < today():
        raise HTTPException(409, "The date of this booking has passed")
    if not is_free(db, vehicle, booking.day, booking.slot):
        raise HTTPException(409, "This vehicle is already taken at that time")
    booking.status = "accepted"
    notify(db, tasks, "accepted", booking, db.get(User, booking.customer_id))
    acted(db, booking, user, "accepted")
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/reject")
def reject(booking_id: int, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    booking = find(db, booking_id, user, "manage")
    expect(booking, "requested")
    booking.status = "rejected"
    acted(db, booking, user, "rejected")
    notify(db, tasks, "rejected", booking, db.get(User, booking.customer_id))
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: int, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    booking = find(db, booking_id, user)
    expect(booking, "requested", "accepted")
    booking.status, booking.lat, booking.lng = "cancelled", None, None
    owner_id = db.get(Vehicle, booking.vehicle_id).owner_id
    for person_id in (booking.customer_id, owner_id):
        if person_id != user.id:  # whoever cancelled already knows
            notify(db, tasks, "cancelled", booking, db.get(User, person_id))
    audit(db, "booking.cancelled", user, str(booking.id))
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/start", dependencies=[Depends(limit("start", 20, 600))])
def start(booking_id: int, data: Start, user: User = Depends(current_user), db: Session = Depends(get_db)):
    booking = find(db, booking_id, user, "owner")
    expect(booking, "accepted")
    if data.code.strip() != booking.start_code:
        raise HTTPException(400, "The start code is wrong")
    booking.status = "started"
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/complete")
def complete(booking_id: int, data: Complete, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The owner enters the hours or acres really done; a trip keeps its agreed fare. The service charge is added to
    the owner's account. The office may finish a job that was never marked started, once its date has come."""
    booking = find(db, booking_id, user, "manage")
    if db.get(Vehicle, booking.vehicle_id).owner_id == user.id:
        expect(booking, "started")
    else:
        expect(booking, *ACTIVE)
        if booking.day > today():
            raise HTTPException(400, "The work date has not come yet")
    if booking.unit in ("km", "seat"):
        booking.amount = booking.estimate  # the fare was agreed when booking
    else:
        booking.quantity = data.quantity
        booking.amount = rupees(booking.rate * data.quantity)
    booking.service_charge = rupees(booking.amount * booking.service_pct / 100)
    booking.status, booking.lat, booking.lng = "completed", None, None
    owner_id = acted(db, booking, user, "completed")
    if booking.service_charge:
        db.add(LedgerEntry(owner_id=owner_id, booking_id=booking.id, amount=booking.service_charge))
    notify(db, tasks, "completed", booking, db.get(User, booking.customer_id))
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/paid")
def paid(booking_id: int, data: Paid, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The customer pays the owner directly; the owner (or the office, for them) records how."""
    booking = find(db, booking_id, user, "manage")
    expect(booking, "completed")
    booking.pay_method = data.method
    acted(db, booking, user, "paid")
    db.commit()
    return view(db, booking, user)


@router.post("/bookings/{booking_id}/location")
def location(booking_id: int, data: Location, user: User = Depends(current_user), db: Session = Depends(get_db)):
    booking = find(db, booking_id, user, "owner")
    expect(booking, *ACTIVE)
    booking.lat, booking.lng, booking.located_at = data.lat, data.lng, datetime.now(timezone.utc)
    db.commit()
    return {"ok": True}
