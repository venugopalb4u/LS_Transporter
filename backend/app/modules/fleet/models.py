from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from ...core.db import Base


class VehicleType(Base):
    __tablename__ = "vehicle_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    category: Mapped[str] = mapped_column(String(8))  # ride, goods or farm
    unit: Mapped[str] = mapped_column(String(6))  # what the rate is for: km, hour or acre
    name_en: Mapped[str] = mapped_column(String(80))
    name_te: Mapped[str] = mapped_column(String(80))
    name_hi: Mapped[str] = mapped_column(String(80))
    service_pct: Mapped[Decimal] = mapped_column(Numeric(4, 1), default=Decimal("5"))


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type_id: Mapped[int] = mapped_column(ForeignKey("vehicle_types.id"), index=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"), index=True)
    reg_no: Mapped[str] = mapped_column(String(15), unique=True)
    title: Mapped[str] = mapped_column(String(80), default="")
    rate: Mapped[int]
    min_fare: Mapped[int] = mapped_column(default=0, server_default="0")  # for types charged per km
    capacity: Mapped[int] = mapped_column(default=1)  # passenger seats
    driver_name: Mapped[str] = mapped_column(String(80), default="")
    driver_mobile: Mapped[str] = mapped_column(String(10), default="")
    status: Mapped[str] = mapped_column(String(8), default="pending")  # pending, approved or blocked
    is_available: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BusyDay(Base):
    """A day the owner has closed, for work taken outside the app or for repairs."""

    __tablename__ = "busy_days"
    __table_args__ = (UniqueConstraint("vehicle_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    day: Mapped[date] = mapped_column(Date)
