"""Register, sign in, own profile."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.db import get_db
from ...core.deps import audit, commit, current_user
from ...core.fields import Language, Mobile, Name, Pin, Short
from ...core.ratelimit import limit
from ...core.security import create_token, hash_secret, verify_secret
from ..users.models import User, Village
from ..users.removal import delete_account

router = APIRouter()

TRIES_BEFORE_PAUSE = 5
TRIES_BEFORE_BLOCK = 15  # then only a PIN reset opens the account
PAUSE = timedelta(minutes=15)


class Login(BaseModel):
    mobile: Mobile
    pin: str


class Profile(BaseModel):
    full_name: Name
    language: Language = "te"
    village_id: int
    address: Short = ""
    landmark: Short = ""
    whatsapp_ok: bool = False


class Register(Profile):
    mobile: Mobile
    pin: Pin


class ChangePin(BaseModel):
    old_pin: str
    new_pin: Pin


def check_village(db: Session, village_id: int) -> None:
    if not (0 < village_id < 2**31 and db.get(Village, village_id)):
        raise HTTPException(400, "Choose your village")


def me_view(user: User) -> dict:
    return {k: getattr(user, k) for k in ("id", "mobile", "full_name", "language", "village_id", "address", "landmark", "whatsapp_ok", "is_admin")}


def signed_in(user: User) -> dict:
    return {"token": create_token(user), "user": me_view(user)}


@router.post("/auth/register", dependencies=[Depends(limit("register", 20, 3600))])
def register(data: Register, db: Session = Depends(get_db)):
    taken = "This mobile number is already registered. Please sign in"
    if db.scalar(select(User.id).where(User.mobile == data.mobile)):
        raise HTTPException(409, "This mobile number is already registered. Please sign in")
    check_village(db, data.village_id)
    user = User(pin_hash=hash_secret(data.pin), **data.model_dump(exclude={"pin"}))
    db.add(user)
    commit(db, taken)
    return signed_in(user)


@router.post("/auth/login", dependencies=[Depends(limit("login", 30, 600))])
def login(data: Login, db: Session = Depends(get_db)):
    # The row is locked so that parallel guesses are counted one by one
    user = db.scalar(select(User).where(User.mobile == data.mobile).with_for_update())
    wrong = HTTPException(401, "Wrong mobile number or PIN")
    if not user or not user.is_active:
        raise wrong
    now = datetime.now(timezone.utc)
    if user.failed_attempts >= TRIES_BEFORE_BLOCK:
        raise HTTPException(423, "This account is locked. Ask the LS Port office to reset the PIN")
    if user.locked_until and user.locked_until > now:
        raise HTTPException(423, "Too many wrong tries. Try again after 15 minutes")
    if not verify_secret(data.pin, user.pin_hash):
        user.failed_attempts += 1
        if user.failed_attempts % TRIES_BEFORE_PAUSE == 0:
            user.locked_until = now + PAUSE
        db.commit()
        raise wrong
    user.failed_attempts, user.locked_until = 0, None
    db.commit()
    return signed_in(user)


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return me_view(user)


@router.patch("/auth/me")
def update_me(data: Profile, user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_village(db, data.village_id)
    for key, value in data.model_dump().items():
        setattr(user, key, value)
    db.commit()
    return me_view(user)


@router.post("/auth/pin", dependencies=[Depends(limit("pin", 10, 600))])
def change_pin(data: ChangePin, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_secret(data.old_pin, user.pin_hash):
        raise HTTPException(400, "The old PIN is wrong")
    if user.is_admin:
        raise HTTPException(400, "Use reset-admin-password.cmd for the admin")
    user.pin_hash = hash_secret(data.new_pin)
    audit(db, "pin.changed", user)
    db.commit()
    return signed_in(user)  # the old token stopped working with the old PIN


class Confirm(BaseModel):
    pin: str


@router.post("/auth/delete", dependencies=[Depends(limit("delete", 10, 600))])
def delete_me(data: Confirm, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.is_admin:
        raise HTTPException(400, "The admin account cannot be deleted")
    if not verify_secret(data.pin, user.pin_hash):
        raise HTTPException(400, "The PIN is wrong")
    delete_account(db, user.id, user)
    return {"ok": True}
