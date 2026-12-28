"""Finding places and measuring a trip, for signed-in people."""
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.db import get_db
from ...core.deps import current_user
from ...core.ratelimit import limit
from ..users.models import User, Village
from . import service

router = APIRouter(prefix="/places")


class Point(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Trip(BaseModel):
    from_point: Point
    to_point: Point


def measure(a: Point, b: Point) -> dict:
    found = service.route((a.lat, a.lng), (b.lat, b.lng))
    if found["km"] < 0.2:
        raise HTTPException(400, "Choose two different places")
    if found["km"] > 300:
        raise HTTPException(400, "This trip is too long")
    return found


@router.post("/route", dependencies=[Depends(limit("route", 120, 600))])
def route(data: Trip, _: User = Depends(current_user)):
    return measure(data.from_point, data.to_point)


@router.get("/search", dependencies=[Depends(limit("places", 60, 600))])
def search(q: str = Query(min_length=3, max_length=80), user: User = Depends(current_user), db: Session = Depends(get_db)):
    village = db.get(Village, user.village_id) if user.village_id else None
    near = (village.lat, village.lng) if village and village.lat is not None else None
    try:
        return service.search(q.strip().lower(), user.language, near)
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(503, "Search is not working now. Tap the place on the map")


@router.get("/name", dependencies=[Depends(limit("places", 60, 600))])
def name(lat: float = Query(ge=-90, le=90), lng: float = Query(ge=-180, le=180), user: User = Depends(current_user)):
    return {"name": service.name_of(lat, lng, user.language)}
