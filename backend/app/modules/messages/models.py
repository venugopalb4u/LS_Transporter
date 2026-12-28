from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ...core.db import Base


class Message(Base):
    """A WhatsApp message about a booking.
    queued: being sent. sent: Meta took it (delivery is not confirmed). manual or failed: waiting for the office.
    done: the office has sent it or phoned."""

    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"))
    event: Mapped[str] = mapped_column(String(12))
    params: Mapped[list] = mapped_column(JSONB)
    body: Mapped[str] = mapped_column(String(1000))
    language: Mapped[str] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(6), index=True)
    error: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
