"""Writes a booking message and sends it on WhatsApp after the response has gone out."""
import logging

import httpx
from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from ...core.config import settings
from ...core.db import SessionLocal
from ..bookings.models import Booking
from ..fleet.models import Vehicle, VehicleType
from ..users.models import User
from .models import Message
from .templates import SLOT_NAMES, TEMPLATES

log = logging.getLogger("lsport.whatsapp")


def configured() -> bool:
    return bool(settings.whatsapp_token and settings.whatsapp_phone_id)


def notify(db: Session, tasks: BackgroundTasks, event: str, booking: Booking, to: User) -> None:
    """Adds to the caller's transaction. Without WhatsApp set up, or without the person's consent,
    the message waits for the office."""
    vehicle = db.get(Vehicle, booking.vehicle_id)
    kind, owner = db.get(VehicleType, vehicle.type_id), db.get(User, vehicle.owner_id)
    lang = to.language
    base = [to.full_name, getattr(kind, f"name_{lang}"), booking.day.strftime("%d-%m-%Y")]
    slot = SLOT_NAMES[lang][booking.slot]
    place = booking.pickup
    if booking.unit == "km":  # a trip: both ends, the distance and the fare
        place = f"{booking.pickup[:120]} → {booking.drop_place[:120]}, {booking.quantity} km, ₹{booking.estimate}"
    params = {
        "request": lambda: [*base, slot, place],
        "booked": lambda: [*base, slot, place],
        "accepted": lambda: [*base, slot, owner.full_name, owner.mobile, booking.start_code],
        "rejected": lambda: [*base, slot],
        "cancelled": lambda: [*base, slot],
        "completed": lambda: [*base, str(booking.amount)],
    }[event]()
    # a template value may not hold line breaks or long runs of spaces
    params = [" ".join(str(p).split()) for p in params]
    body = TEMPLATES[event][lang]
    for number, value in reversed(list(enumerate(params, 1))):
        body = body.replace(f"{{{number}}}", value)
    message = Message(user_id=to.id, booking_id=booking.id, event=event, params=params, body=body[:1000],
                      language=lang, status="queued" if configured() and to.whatsapp_ok else "manual")
    db.add(message)
    db.flush()
    if message.status == "queued":
        tasks.add_task(deliver, message.id)


def send_whatsapp(mobile: str, event: str, language: str, params: list[str]) -> None:
    response = httpx.post(
        f"https://graph.facebook.com/{settings.whatsapp_api_version}/{settings.whatsapp_phone_id}/messages",
        headers={"Authorization": f"Bearer {settings.whatsapp_token}"}, timeout=20,
        json={"messaging_product": "whatsapp", "to": f"91{mobile}", "type": "template", "template": {
            "name": f"lsport_{event}", "language": {"code": language},
            "components": [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}]}})
    if response.status_code >= 300:
        try:
            detail = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            detail = response.text
        raise RuntimeError(detail)


def deliver(message_id: int) -> None:
    with SessionLocal() as db:
        message = db.get(Message, message_id, with_for_update=True)
        if not message or message.status != "queued":
            return
        try:
            send_whatsapp(db.get(User, message.user_id).mobile, message.event, message.language, message.params)
            message.status = "sent"
        except (httpx.HTTPError, RuntimeError) as error:
            log.warning("WhatsApp message %s failed: %s", message.id, error)
            message.status, message.error = "failed", str(error)[:200]
        db.commit()
