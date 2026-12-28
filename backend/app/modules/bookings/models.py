from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, false, func
from sqlalchemy.orm import Mapped, mapped_column

from ...core.db import Base


class Booking(Base):
    """requested -> accepted -> started -> completed, or rejected / cancelled on the way."""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), index=True)
    booked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # the office, for a phone booking
    day: Mapped[date] = mapped_column(Date, index=True)
    slot: Mapped[str] = mapped_column(String(9))
    quantity: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    # Copied at booking time, so a later rate change does not alter this booking
    unit: Mapped[str] = mapped_column(String(6))
    rate: Mapped[int]
    service_pct: Mapped[Decimal] = mapped_column(Numeric(4, 1))
    estimate: Mapped[int]
    amount: Mapped[int | None]
    service_charge: Mapped[int] = mapped_column(default=0)
    pickup: Mapped[str] = mapped_column(String(200))
    drop_place: Mapped[str] = mapped_column(String(200), default="")
    # for a trip priced by distance
    min_fare: Mapped[int] = mapped_column(default=0, server_default="0")
    from_lat: Mapped[float | None]
    from_lng: Mapped[float | None]
    to_lat: Mapped[float | None]
    to_lng: Mapped[float | None]
    approximate: Mapped[bool] = mapped_column(default=False, server_default=false())  # road distance was not available
    status: Mapped[str] = mapped_column(String(10), default="requested")
    start_code: Mapped[str] = mapped_column(String(4))
    pay_method: Mapped[str | None] = mapped_column(String(4))
    lat: Mapped[float | None]
    lng: Mapped[float | None]
    located_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LedgerEntry(Base):
    """What an owner owes the app: charges are positive, money received is negative."""

    __tablename__ = "ledger"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id"), unique=True)
    amount: Mapped[int]
    note: Mapped[str] = mapped_column(String(100), default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
