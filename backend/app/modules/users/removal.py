"""Deleting an account. The person's details are removed; bookings stay as dates and amounts, because they are also
the other side's record and the basis of the service charge. The number is free to register again."""
import secrets

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from ...core.deps import audit
from ...core.security import hash_secret
from ..bookings.models import Booking
from ..fleet.models import BusyDay, Vehicle
from ..fleet.router import balance
from ..messages.models import Message
from .models import AuditLog, User

NAME = "Deleted user"
GONE_MOBILE = "X"  # a real number never starts with this
GONE_VEHICLE = "DELETED-"  # a real registration number never has a hyphen here


def delete_account(db: Session, user_id: int, by: User) -> None:
    """Commits. Refused while something is still open between this person and another, or money is pending."""
    person = db.get(User, user_id, with_for_update=True)
    if not person or person.mobile.startswith(GONE_MOBILE):
        raise HTTPException(404, "Person not found")
    if person.is_admin:
        raise HTTPException(400, "The admin account cannot be deleted")
    vehicles = db.scalars(select(Vehicle).where(Vehicle.owner_id == person.id).with_for_update()).all()
    theirs = or_(Booking.customer_id == person.id, Booking.vehicle_id.in_([v.id for v in vehicles]))
    if db.scalar(select(func.count()).select_from(Booking).where(
            theirs, Booking.status.in_(("requested", "accepted", "started")))):
        raise HTTPException(409, "Finish or cancel the open bookings first")
    if balance(db, person.id) > 0:
        raise HTTPException(409, "Pay the pending service charge first")

    # messages hold names, phone numbers and places of both sides
    booking_ids = select(Booking.id).where(theirs)
    db.execute(delete(Message).where(or_(Message.user_id == person.id, Message.booking_id.in_(booking_ids))))
    db.execute(update(Booking).where(Booking.customer_id == person.id).values(
        pickup="", drop_place="", from_lat=None, from_lng=None, to_lat=None, to_lng=None,
        lat=None, lng=None, located_at=None))

    removed = [person.mobile]
    for vehicle in vehicles:
        removed.append(vehicle.reg_no)
        db.execute(delete(BusyDay).where(BusyDay.vehicle_id == vehicle.id))
        if db.scalar(select(func.count()).select_from(Booking).where(Booking.vehicle_id == vehicle.id)):
            vehicle.reg_no = f"{GONE_VEHICLE}{vehicle.id}"
            vehicle.title = vehicle.driver_name = vehicle.driver_mobile = ""
            vehicle.status, vehicle.is_available = "blocked", False
        else:
            db.delete(vehicle)
    for text in removed:  # the record of actions keeps what was done, not who
        db.execute(update(AuditLog).where(AuditLog.detail.contains(text, autoescape=True))
                   .values(detail=func.replace(AuditLog.detail, text, "deleted")))

    person.mobile = f"{GONE_MOBILE}{person.id:09d}"
    person.full_name, person.address, person.landmark, person.village_id = NAME, "", "", None
    person.pin_hash = hash_secret(secrets.token_urlsafe(24))
    person.is_active = person.whatsapp_ok = False
    audit(db, "account.deleted", by, f"user {person.id}")
    db.commit()
