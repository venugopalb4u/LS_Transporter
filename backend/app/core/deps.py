"""Who is asking. Every signed-in route goes through these."""
import hmac

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..modules.users.models import AuditLog, User
from .db import get_db
from .security import read_token, stamp

bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials:
        try:
            user_id, mark = read_token(credentials.credentials)
        except (jwt.InvalidTokenError, ValueError):
            pass
        else:
            user = db.get(User, user_id)
            if user and user.is_active and hmac.compare_digest(mark, stamp(user.pin_hash)):
                return user
    raise HTTPException(401, "Please sign in again")


def admin(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(403, "You do not have permission to do this")
    return user


def audit(db: Session, action: str, user: User | None, detail: str = "") -> None:
    """Add to the caller's transaction; the caller commits."""
    db.add(AuditLog(action=action, user_id=user.id if user else None, detail=detail[:200]))


def commit(db: Session, duplicate_message: str) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, duplicate_message)
