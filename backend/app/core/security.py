import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import settings


def hash_secret(secret: str) -> str:
    return bcrypt.hashpw(secret.encode(), bcrypt.gensalt()).decode()


def verify_secret(secret: str, hashed: str) -> bool:
    data = secret.encode()  # bcrypt rejects input over 72 bytes
    return len(data) <= 72 and bcrypt.checkpw(data, hashed.encode())


def stamp(pin_hash: str) -> str:
    """Tokens carry this fingerprint, so changing the PIN ends every old session."""
    return hashlib.sha256(pin_hash.encode()).hexdigest()[:16]


def create_token(user) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user.id), "v": stamp(user.pin_hash), "exp": expires}, settings.jwt_secret, algorithm="HS256")


def read_token(token: str) -> tuple[int, str]:
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    return int(claims["sub"]), claims.get("v", "")
