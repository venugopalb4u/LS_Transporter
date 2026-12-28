"""Create the admin, or set a new password for one: python -m app.create_admin"""
from getpass import getpass

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select

from .core.db import SessionLocal
from .core.fields import Mobile
from .core.security import hash_secret
from .models import User


def main():
    try:
        mobile = TypeAdapter(Mobile).validate_python(input("Your mobile number: "))
    except ValidationError:
        raise SystemExit("Enter a 10 digit mobile number.")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.mobile == mobile))
        name = user.full_name if user else input("Your name: ").strip()
        password = getpass("Password (at least 8 characters): ")
        if not name or not 8 <= len(password.encode()) <= 72:
            raise SystemExit("A name is needed, and a password of 8 to 72 characters.")
        if password != getpass("Password again: "):
            raise SystemExit("The passwords are not the same.")
        if not user:
            user = User(mobile=mobile, full_name=name, language="en")
            db.add(user)
        user.pin_hash, user.is_admin, user.is_active = hash_secret(password), True, True
        user.failed_attempts, user.locked_until = 0, None
        db.commit()
    print(f"Admin ready: {mobile}")


if __name__ == "__main__":
    main()
