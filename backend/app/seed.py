"""Add vehicle types and the first village, and optionally demo vehicles: python -m app.seed [demo]"""
import sys

from sqlalchemy import select

from .core.config import settings
from .core.db import SessionLocal
from .core.security import hash_secret
from .models import User, Vehicle, VehicleType, Village

DEMO_PIN = "246810"

# code, category, unit, English, Telugu, Hindi
TYPES = [
    ("bike", "ride", "km", "Bike", "బైక్", "बाइक"),
    ("auto", "ride", "km", "Auto", "ఆటో", "ऑटो"),
    ("auto7", "ride", "km", "7 seater auto", "7 సీటర్ ఆటో", "7 सीटर ऑटो"),
    ("goods_auto", "goods", "km", "Goods auto", "గూడ్స్ ఆటో", "माल ऑटो"),
    ("trolley", "goods", "km", "Tractor trolley", "ట్రాక్టర్ ట్రాలీ", "ट्रैक्टर ट्रॉली"),
    ("big_trolley", "goods", "km", "Big trolley", "పెద్ద ట్రాలీ", "बड़ी ट्रॉली"),
    ("tractor", "farm", "hour", "Tractor for field work", "పొలం పనికి ట్రాక్టర్", "खेत के काम का ट्रैक्टर"),
    ("harvester", "farm", "acre", "Harvester", "హార్వెస్టర్ (వరి కోత యంత్రం)", "हार्वेस्टर"),
    ("jcb", "farm", "hour", "JCB", "జెసిబి", "जेसीबी"),
]


def seed_basics(db) -> Village:
    have = set(db.scalars(select(VehicleType.code)))
    for code, category, unit, en, te, hi in TYPES:
        if code not in have:
            db.add(VehicleType(code=code, category=category, unit=unit, name_en=en, name_te=te, name_hi=hi))
    village = db.scalar(select(Village).where(Village.name_en == "Indresham"))
    if not village:
        village = Village(name_en="Indresham", name_te="ఇంద్రేశం", name_hi="इंद्रेशम", mandal="Patancheru", district="Sangareddy")
        db.add(village)
    db.flush()
    return village


def main():
    with SessionLocal() as db:
        village = seed_basics(db)
        if "demo" in sys.argv:
            if settings.is_production:
                raise SystemExit("Demo data is not for a live server.")
            demo = [("9000000001", "Demo Auto Owner", "auto7", "TS00DEMO0001", 20, 80, 7),
                    ("9000000002", "Demo Tractor Owner", "trolley", "TS00DEMO0002", 40, 400, 1),
                    ("9000000003", "Demo Harvester Owner", "harvester", "TS00DEMO0003", 2200, 0, 1)]
            for mobile, name, code, reg_no, rate, min_fare, seats in demo:
                if db.scalar(select(User.id).where(User.mobile == mobile)):
                    continue
                owner = User(mobile=mobile, full_name=name, pin_hash=hash_secret(DEMO_PIN), village_id=village.id)
                db.add(owner)
                db.flush()
                kind = db.scalar(select(VehicleType).where(VehicleType.code == code))
                db.add(Vehicle(owner_id=owner.id, type_id=kind.id, village_id=village.id, reg_no=reg_no,
                               rate=rate, min_fare=min_fare, capacity=seats, status="approved"))
            if not db.scalar(select(User.id).where(User.mobile == "8000000001")):
                db.add(User(mobile="8000000001", full_name="Demo Farmer", pin_hash=hash_secret(DEMO_PIN), village_id=village.id))
            print(f"Demo owners 9000000001 to 9000000003 and farmer 8000000001, PIN {DEMO_PIN}. Rates are examples only.")
        db.commit()
    print("Vehicle types and the village Indresham are ready.")


if __name__ == "__main__":
    main()
