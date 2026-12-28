from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func, false
from sqlalchemy.orm import Mapped, mapped_column

from ...core.db import Base


class Village(Base):
    __tablename__ = "villages"

    id: Mapped[int] = mapped_column(primary_key=True)
    name_en: Mapped[str] = mapped_column(String(80), unique=True)
    name_te: Mapped[str] = mapped_column(String(80), default="")
    name_hi: Mapped[str] = mapped_column(String(80), default="")
    mandal: Mapped[str] = mapped_column(String(80), default="")
    district: Mapped[str] = mapped_column(String(80), default="")
    lat: Mapped[float | None]  # set by the office, so it can be picked as a place
    lng: Mapped[float | None]


class User(Base):
    """One mobile number is one account. The same person can book vehicles and also own them."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    mobile: Mapped[str] = mapped_column(String(10), unique=True)
    full_name: Mapped[str] = mapped_column(String(80))
    pin_hash: Mapped[str] = mapped_column(String(100))
    language: Mapped[str] = mapped_column(String(2), default="te")
    village_id: Mapped[int | None] = mapped_column(ForeignKey("villages.id"))
    address: Mapped[str] = mapped_column(String(200), default="")
    landmark: Mapped[str] = mapped_column(String(200), default="")
    whatsapp_ok: Mapped[bool] = mapped_column(default=False, server_default=false())  # agreed to messages
    is_admin: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    failed_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(40))
    detail: Mapped[str] = mapped_column(String(200), default="")
