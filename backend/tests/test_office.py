from datetime import timedelta

from app.core.config import settings
from app.modules.fleet.router import today
from app.modules.messages import service

from .conftest import register
from .test_bookings import TRACTOR_HOURS, vehicle


def phone(vehicle_id, **more):
    return {"mobile": "8000000009", "full_name": "Caller", "village_id": 1, "vehicle_id": vehicle_id,
            "day": str(today() + timedelta(days=1)), "slot": "morning", "quantity": 2, "pickup": "Near\nthe school", **more}


def test_phone_booking_without_whatsapp_setup(client, admin):
    owner = register(client, "9000000001")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    assert client.post("/api/admin/bookings", headers=owner, json=phone(tractor)).status_code == 403

    booking = client.post("/api/admin/bookings", headers=admin, json=phone(tractor)).json()
    assert booking["by_office"] and booking["customer"]["mobile"] == "8000000009"
    assert client.get("/api/admin/caller?mobile=8000000009", headers=admin).json()["person"]["full_name"] == "Caller"
    box = client.get("/api/admin/messages", headers=admin).json()
    assert not box["automatic"] and {m["mobile"] for m in box["items"]} == {"9000000001", "8000000009"}
    assert all(m["status"] == "manual" and "{" not in m["body"] and "\n" not in m["body"] for m in box["items"])

    path = f"/api/bookings/{booking['id']}"
    accepted = client.post(path + "/accept", headers=owner).json()
    assert accepted["start_code"] is None
    code = client.get("/api/admin/bookings", headers=admin).json()[0]["start_code"]
    assert code in client.get("/api/admin/messages", headers=admin).json()["items"][0]["body"]

    assert client.post(path + "/cancel", headers=admin).status_code == 200
    latest = client.get("/api/admin/messages", headers=admin).json()["items"][:2]
    assert {m["mobile"] for m in latest} == {"9000000001", "8000000009"}
    client.post(f"/api/admin/messages/{latest[0]['id']}/done", headers=admin)
    assert client.get("/api/admin/messages", headers=admin).json()["items"][-1]["status"] == "done"


def test_failed_booking_leaves_no_account(client, admin):
    r = client.post("/api/admin/bookings", headers=admin, json=phone(999))
    assert r.status_code == 409
    assert client.get("/api/admin/caller?mobile=8000000009", headers=admin).json()["person"] is None


def test_sends_only_with_consent_and_records_failures(client, admin, monkeypatch):
    sent = []
    monkeypatch.setattr(settings, "whatsapp_token", "t")
    monkeypatch.setattr(settings, "whatsapp_phone_id", "1")
    monkeypatch.setattr(service, "send_whatsapp", lambda *args: sent.append(args))
    owner = register(client, "9000000001")  # has not agreed
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    client.post("/api/admin/bookings", headers=admin, json=phone(tractor, whatsapp_ok=True, language="en"))
    assert [(a[0], a[1], a[2]) for a in sent] == [("8000000009", "booked", "en")]
    statuses = {m["mobile"]: m["status"] for m in client.get("/api/admin/messages", headers=admin).json()["items"]}
    assert statuses == {"9000000001": "manual", "8000000009": "sent"}

    def refuse(*args):
        raise RuntimeError("template not found")

    monkeypatch.setattr(service, "send_whatsapp", refuse)
    client.post("/api/admin/bookings", headers=admin, json=phone(tractor, slot="evening"))
    failed = [m for m in client.get("/api/admin/messages", headers=admin).json()["items"] if m["status"] == "failed"]
    assert failed[0]["error"] == "template not found"


def test_office_works_for_an_owner_without_a_smartphone(client, admin):
    owner, farmer, other = register(client, "9000000001"), register(client, "8000000001"), register(client, "8000000002")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)

    def request(days):
        body = {"vehicle_id": tractor, "day": str(today() + timedelta(days=days)), "slot": "morning",
                "quantity": 2, "pickup": "Field"}
        return f"/api/bookings/{client.post('/api/bookings', headers=farmer, json=body).json()['id']}"

    now, later = request(0), request(1)
    assert client.post(now + "/accept", headers=other).status_code == 404
    assert client.post(now + "/accept", headers=admin).status_code == 200
    mine = [m for m in client.get("/api/admin/messages", headers=admin).json()["items"] if m["mobile"] == "9000000001"]
    assert sorted(m["status"] for m in mine) == ["done", "manual"]  # only the answered request is closed

    client.post(later + "/accept", headers=admin)
    assert client.post(later + "/complete", headers=admin, json={"quantity": 2}).status_code == 400  # not yet
    assert client.post(now + "/complete", headers=owner, json={"quantity": 2}).status_code == 409  # not started
    done = client.post(now + "/complete", headers=admin, json={"quantity": 3}).json()
    assert (done["amount"], done["service_charge"]) == (3000, 150)
    assert client.post(now + "/paid", headers=admin, json={"method": "cash"}).json()["pay_method"] == "cash"

    # the charge is the owner's, not the office's
    assert client.get("/api/my/ledger", headers=owner).json()["balance"] == 150
    assert client.get("/api/my/ledger", headers=admin).json()["balance"] == 0

    settings_limit, settings.dues_limit = settings.dues_limit, 150
    try:
        third = request(2)
        assert client.post(third + "/accept", headers=admin).status_code == 409
        assert client.post(third + "/reject", headers=admin).json()["status"] == "rejected"
    finally:
        settings.dues_limit = settings_limit


def test_office_registers_an_owner_and_vehicle(client, admin):
    farmer = register(client, "8000000001")
    truck = {"type_id": TRACTOR_HOURS, "reg_no": "ts15 ab 4321", "village_id": 1, "rate": 900}
    body = {"mobile": "9000000077", "full_name": "Mallaiah", "vehicle": truck, "approve": True}
    assert client.post("/api/admin/owners", headers=farmer, json=body).status_code == 403
    assert client.post("/api/admin/owners", headers=admin, json=body).json()["status"] == "approved"

    owner = client.get("/api/admin/users?q=9000000077", headers=admin).json()[0]
    assert owner["full_name"] == "Mallaiah" and owner["village"]["id"] == 1
    day = str(today() + timedelta(days=1))
    found = client.get(f"/api/vehicles/search?type_id={TRACTOR_HOURS}&day={day}&slot=morning", headers=farmer).json()
    assert [v["owner"] for v in found] == ["Mallaiah"]

    # a second vehicle for the same owner, waiting for documents
    second = {"mobile": "9000000077", "vehicle": {**truck, "reg_no": "TS15AB5555"}}
    assert client.post("/api/admin/owners", headers=admin, json=second).json()["status"] == "pending"

    # a number already taken leaves no new account behind
    clash = {"mobile": "9000000088", "full_name": "Other", "vehicle": truck}
    assert client.post("/api/admin/owners", headers=admin, json=clash).status_code == 409
    assert client.get("/api/admin/caller?mobile=9000000088", headers=admin).json()["person"] is None


def test_office_changes_rate_and_closes_dates(client, admin):
    owner, farmer = register(client, "9000000001"), register(client, "8000000001")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    path, day = f"/api/admin/vehicles/{tractor}", str(today() + timedelta(days=1))
    search = f"/api/vehicles/search?type_id={TRACTOR_HOURS}&day={day}&slot=morning"
    body = {"vehicle_id": tractor, "day": day, "slot": "morning", "quantity": 1, "pickup": "Field"}
    booking = client.post("/api/bookings", headers=farmer, json=body).json()
    change = {"village_id": 1, "rate": 1200}

    assert client.patch(path, headers=farmer, json=change).status_code == 403
    assert client.post(path + "/busy", headers=owner, json={"day": day, "busy": True}).status_code == 403
    assert client.patch(path, headers=admin, json=change).json()["rate"] == 1200
    assert client.get("/api/bookings", headers=farmer).json()[0]["rate"] == 1000  # a booking keeps its price
    assert client.get(search, headers=register(client, "8000000002")).json()[0]["rate"] == 1200

    client.post(f"/api/bookings/{booking['id']}/accept", headers=owner)
    closed = client.post(path + "/busy", headers=admin, json={"day": day, "busy": True}).json()
    assert closed["booked"] == 1 and closed["busy_days"] == [day]
    assert client.get("/api/bookings", headers=farmer).json()[0]["status"] == "accepted"
    assert client.get(search, headers=farmer).json() == []
    assert client.get(path, headers=admin).json()["busy_days"] == [day]
    assert client.post(path + "/busy", headers=admin, json={"day": day, "busy": False}).json()["busy_days"] == []

    client.patch(path, headers=admin, json={**change, "is_available": False})
    assert client.get("/api/my/vehicles", headers=owner).json()[0]["is_available"] is False
