from datetime import timedelta

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import AuditLog, Booking, Message, User, Vehicle
from app.modules.fleet.router import today

from .conftest import ADMIN, auth, login, register
from .test_bookings import TRACTOR_HOURS, vehicle


def test_delete_account_removes_details_and_keeps_amounts(client, admin):
    owner, farmer = register(client, "9000000001", "Owner"), register(client, "8000000001", "Farmer Name")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    booking = client.post("/api/bookings", headers=farmer, json={
        "vehicle_id": tractor, "day": str(today() + timedelta(days=1)), "slot": "morning",
        "quantity": 2, "pickup": "Secret field"}).json()
    path = f"/api/bookings/{booking['id']}"
    client.post(path + "/accept", headers=owner)

    assert client.post("/api/auth/delete", headers=farmer, json={"pin": "0000"}).status_code == 400
    assert client.post("/api/auth/delete", headers=farmer, json={"pin": "4321"}).status_code == 409  # booking open
    code = client.get("/api/bookings", headers=farmer).json()[0]["start_code"]
    client.post(path + "/start", headers=owner, json={"code": code})
    client.post(path + "/complete", headers=owner, json={"quantity": 2})
    assert client.post("/api/auth/delete", headers=owner, json={"pin": "4321"}).status_code == 409  # money pending

    assert client.post("/api/auth/delete", headers=farmer, json={"pin": "4321"}).status_code == 200
    assert client.get("/api/auth/me", headers=farmer).status_code == 401
    assert login(client, "8000000001", "4321").status_code == 401
    with SessionLocal() as db:
        kept = db.get(Booking, booking["id"])
        assert (kept.pickup, kept.amount) == ("", 2000)
        assert db.scalar(select(Message.id)) is None
        assert not db.scalar(select(AuditLog.id).where(AuditLog.detail.contains("8000000001")))
        assert not db.scalar(select(User.id).where(User.full_name == "Farmer Name"))
    register(client, "8000000001")  # the number is free again


def test_office_deletes_an_owner(client, admin):
    owner = register(client, "9000000001", "Owner")
    vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    person = client.get("/api/admin/users?q=9000000001", headers=admin).json()[0]
    assert client.post(f"/api/admin/users/{person['id']}/delete", headers=owner).status_code == 403
    assert client.post(f"/api/admin/users/{person['id']}/delete", headers=admin).status_code == 200
    assert [u["is_admin"] for u in client.get("/api/admin/users", headers=admin).json()] == [True]
    assert client.get("/api/admin/vehicles", headers=admin).json() == []
    with SessionLocal() as db:
        assert db.scalar(select(Vehicle.id)) is None
    assert client.post(f"/api/admin/users/{person['id']}/delete", headers=admin).status_code == 404


def test_admin_cannot_be_deleted(client):
    admin = auth(login(client, *ADMIN))
    assert client.post("/api/auth/delete", headers=admin, json={"pin": ADMIN[1]}).status_code == 400
