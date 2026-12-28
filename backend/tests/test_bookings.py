from datetime import timedelta

from app.modules.fleet.router import today

from .conftest import register

TRACTOR_HOURS, AUTO7 = 7, 3
HOME, TOWN = {"lat": 17.50, "lng": 78.20}, {"lat": 17.55, "lng": 78.25}


def vehicle(client, admin, owner, type_id, reg_no, rate, capacity=1):
    r = client.post("/api/my/vehicles", headers=owner, json={
        "type_id": type_id, "reg_no": reg_no, "village_id": 1, "rate": rate, "capacity": capacity})
    assert r.status_code == 200, r.text
    vehicle_id = r.json()["id"]
    client.post(f"/api/admin/vehicles/{vehicle_id}/status", headers=admin, json={"status": "approved"})
    return vehicle_id


def book(client, who, vehicle_id, quantity, slot="morning", days=1):
    return client.post("/api/bookings", headers=who, json={
        "vehicle_id": vehicle_id, "day": str(today() + timedelta(days=days)), "slot": slot,
        "quantity": quantity, "pickup": "Field near the tank"})


def test_full_trip_and_service_charge(client, admin):
    owner, farmer, other = register(client, "9000000001"), register(client, "8000000001"), register(client, "8000000002")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1234", 1000)
    booking = book(client, farmer, tractor, 2).json()
    assert booking["estimate"] == 2000 and booking["owner"]["mobile"] is None

    path = f"/api/bookings/{booking['id']}"
    assert client.post(path + "/accept", headers=farmer).status_code == 404
    assert client.post(path + "/accept", headers=other).status_code == 404
    accepted = client.post(path + "/accept", headers=owner).json()
    assert accepted["customer"]["mobile"] == "8000000001" and accepted["start_code"] is None
    code = client.get("/api/bookings", headers=farmer).json()[0]["start_code"]

    assert client.post(path + "/location", headers=owner, json={"lat": 17.5, "lng": 78.2}).status_code == 200
    assert client.post(path + "/location", headers=farmer, json={"lat": 1, "lng": 1}).status_code == 404
    assert client.get("/api/bookings", headers=farmer).json()[0]["location"]["lat"] == 17.5

    wrong = "0000" if code != "0000" else "1111"
    assert client.post(path + "/start", headers=owner, json={"code": wrong}).status_code == 400
    assert client.post(path + "/start", headers=owner, json={"code": code}).status_code == 200
    assert client.post(path + "/cancel", headers=farmer).status_code == 409
    done = client.post(path + "/complete", headers=owner, json={"quantity": 2.5}).json()
    assert (done["amount"], done["service_charge"], done["location"]) == (2500, 125, None)
    assert client.post(path + "/complete", headers=owner, json={"quantity": 2.5}).status_code == 409
    assert client.get("/api/my/ledger", headers=owner).json()["balance"] == 125

    pay = f"/api/admin/dues/{client.get('/api/admin/dues', headers=admin).json()[0]['owner_id']}/payment"
    assert client.post(pay, headers=admin, json={"amount": 200}).status_code == 400
    assert client.post(pay, headers=admin, json={"amount": 125}).json()["balance"] == 0


def test_no_double_booking(client, admin):
    owner, a, b = register(client, "9000000001"), register(client, "8000000001"), register(client, "8000000002")
    tractor = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB1111", 900)
    first, second = book(client, a, tractor, 1).json(), book(client, b, tractor, 1, slot="full").json()
    assert client.post(f"/api/bookings/{first['id']}/accept", headers=owner).status_code == 200
    assert client.post(f"/api/bookings/{second['id']}/accept", headers=owner).status_code == 409
    assert book(client, b, tractor, 1).status_code == 409


def test_unapproved_closed_and_private(client, admin):
    owner, farmer = register(client, "9000000001"), register(client, "8000000001")
    pending = client.post("/api/my/vehicles", headers=owner, json={
        "type_id": TRACTOR_HOURS, "reg_no": "ts15 ab 9999", "village_id": 1, "rate": 900}).json()
    assert pending["reg_no"] == "TS15AB9999" and book(client, farmer, pending["id"], 1).status_code == 409

    ready = vehicle(client, admin, owner, TRACTOR_HOURS, "TS15AB8888", 900)
    day = str(today() + timedelta(days=1))
    query = f"/api/vehicles/search?type_id={TRACTOR_HOURS}&day={day}&slot=morning"
    assert [v["id"] for v in client.get(query, headers=farmer).json()] == [ready]
    assert client.get(query, headers=owner).json() == []
    client.post(f"/api/my/vehicles/{ready}/busy", headers=owner, json={"day": day, "busy": True})
    assert client.get(query, headers=farmer).json() == []
    assert client.get("/api/admin/users", headers=farmer).status_code == 403
    assert client.patch(f"/api/my/vehicles/{ready}", headers=farmer, json={"village_id": 1, "rate": 1}).status_code == 404


def test_trip_is_priced_by_distance(client, admin):
    owner, farmer = register(client, "9000000001"), register(client, "8000000001")
    near = vehicle(client, admin, owner, AUTO7, "TS15AB2222", 20, capacity=7)
    client.patch(f"/api/my/vehicles/{near}", headers=owner, json={"village_id": 1, "rate": 20, "min_fare": 80, "capacity": 7})

    trip = client.post("/api/places/route", headers=farmer, json={"from_point": HOME, "to_point": TOWN}).json()
    assert 9 < trip["km"] < 11 and trip["approximate"]
    assert client.post("/api/places/route", headers=farmer, json={"from_point": HOME, "to_point": HOME}).status_code == 400

    day = str(today() + timedelta(days=1))
    listed = client.get(f"/api/vehicles/search?category=ride&day={day}&slot=morning", headers=farmer).json()
    assert [(v["id"], v["min_fare"]) for v in listed] == [(near, 80)]

    body = {"vehicle_id": near, "day": day, "slot": "morning", "pickup": "Home", "drop_place": "Market"}
    assert client.post("/api/bookings", headers=farmer, json=body).status_code == 400
    # a distance sent by the phone is ignored
    booking = client.post("/api/bookings", headers=farmer, json={**body, "from_point": HOME, "to_point": TOWN, "quantity": 1}).json()
    assert booking["quantity"] == trip["km"] and booking["estimate"] == int(trip["km"] * 20 + 0.5)

    short = client.post("/api/bookings", headers=farmer, json={
        **body, "slot": "evening", "from_point": HOME, "to_point": {"lat": 17.505, "lng": 78.20}}).json()
    assert short["estimate"] == 80

    path = f"/api/bookings/{booking['id']}"
    client.post(path + "/accept", headers=owner)
    code = client.get("/api/bookings", headers=farmer).json()[-1]["start_code"]
    client.post(path + "/start", headers=owner, json={"code": code})
    done = client.post(path + "/complete", headers=owner, json={"quantity": 99}).json()
    assert done["amount"] == booking["estimate"]
