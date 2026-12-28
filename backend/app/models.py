"""Imports every table, so migrations and tests see them all. Add new ones here."""
from .modules.bookings.models import Booking, LedgerEntry  # noqa: F401
from .modules.fleet.models import BusyDay, Vehicle, VehicleType  # noqa: F401
from .modules.messages.models import Message  # noqa: F401
from .modules.users.models import AuditLog, User, Village  # noqa: F401
