from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError, OperationalError

from conftest import booking_body, signed_in


def test_readiness_and_roles(client, password):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/ready").json() == {"status": "ready"}
    assert client.get("/api/admin/customers").status_code == 401
    response = signed_in(client, password, "staff")
    assert "HttpOnly" in response.headers["set-cookie"] and "SameSite=strict" in response.headers["set-cookie"]
    assert client.get("/api/admin/customers").status_code == 200
    assert client.post("/api/admin/employees", json={"name": "Staff attempt"}).status_code == 403
    assert client.post("/api/auth/logout", headers={"Origin": "https://untrusted.example"}).status_code == 403
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_validation_and_login_limit(client, client_data, monkeypatch):
    from types import SimpleNamespace
    from app import auth

    monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: 1_800_000_010))
    response = client.post("/api/bookings", json=booking_body(client_data, phone="invalid private number"))
    assert response.status_code == 422
    assert "invalid private number" not in response.text
    assert client.post("/api/bookings", json=booking_body(client_data, starts_at="2026-01-01T10:00:00")).status_code == 422
    for _ in range(12):
        response = client.post("/api/auth/login", json={"email": "owner@example.test", "password": "bad-value"})
        assert response.status_code == 401
    response = client.post("/api/auth/login", json={"email": "owner@example.test", "password": "bad-value"})
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_concurrent_public_booking_and_private_tracking(client, shop, client_data, tomorrow):
    from app.main import app
    barrier = Barrier(2)

    def book(phone):
        with TestClient(app, headers={"Origin": "http://127.0.0.1:5173"}, client=("127.0.0.1", 52001)) as other:
            barrier.wait(5)
            return other.post("/api/bookings", json=booking_body(client_data, phone))

    with ThreadPoolExecutor(2) as threads:
        responses = list(threads.map(book, ["+994501000001", "+994501000002"]))
    assert sorted(item.status_code for item in responses) == [201, 409], [item.text for item in responses]
    chosen = next(item.json() for item in responses if item.status_code == 201)
    token = chosen["token"]
    track = client.post("/api/track", json={"token": token})
    assert track.json()["status"] == "pending"
    assert not {"phone", "customer", "token", "tracking_hash"} & track.json().keys()
    assert client.post("/api/track", json={"token": "A" * 43}).status_code == 404
    slots = client.get("/api/availability", params={"service_id": client_data["service"],
                       "employee_id": client_data["employee"], "day": tomorrow.date().isoformat()}).json()["slots"]
    assert client_data["start"] not in slots
    assert (tomorrow + timedelta(hours=1, minutes=30)).isoformat() in slots


def test_database_exclusion_guards_direct_concurrent_writes(shop, client_data, tomorrow):
    import secrets
    from app.db import run
    with shop.begin() as db:
        business = run(db, "SELECT id FROM business").scalar_one()
        customer = run(db, """
            INSERT INTO customer(business_id,name,phone) VALUES (:business,'Test','+994501234567') RETURNING id
        """, business=business).scalar_one()
    barrier = Barrier(2)
    start = tomorrow + timedelta(hours=2)

    def write(db):
        run(db, """
            INSERT INTO reservation (business_id,employee_id,customer_id,service_id,kind,status,
                                     starts_at,ends_at,price,tracking_hash)
            VALUES (:business,:employee,:customer,:service,'appointment','pending',:start,:end,2500,:hash)
        """, business=business, employee=client_data["employee"], service=client_data["service"],
            customer=customer, start=start, end=start + timedelta(minutes=30), hash=secrets.token_hex())

    def insert(_):
        try:
            with shop.begin() as db:
                barrier.wait(5)
                write(db)
            return "created"
        except IntegrityError as error:
            return error.orig.diag.constraint_name
        except OperationalError as error:
            if error.orig.sqlstate == "40P01":
                return "deadlock"
            raise

    with ThreadPoolExecutor(2) as threads:
        result = list(threads.map(insert, range(2)))
    assert result.count("created") == 1 and ({"reservation_overlap", "deadlock"} & set(result))
    with pytest.raises(IntegrityError) as failure:
        with shop.begin() as db:
            write(db)
    assert failure.value.orig.diag.constraint_name == "reservation_overlap"


def test_block_schedule_reschedule_and_historic_price(client, password, client_data, tomorrow):
    signed_in(client, password)
    initial = booking_body(client_data)
    worker = client_data["employee"]
    service = client_data["service"]
    booking = client.post("/api/bookings", json=initial)
    assert booking.status_code == 201, booking.text
    identifier = booking.json()["id"]
    response = client.put(f"/api/admin/employees/{worker}/schedule", json={"shifts": []})
    assert response.status_code == 409
    assert client.put(f"/api/admin/services/{service}", json={
        "name_en": "Updated service", "name_az": "Yeni xidmət", "duration": 45, "price": 9000,
    }).status_code == 200
    response = client.patch(f"/api/admin/bookings/{identifier}/time", json={
        "employee_id": worker, "starts_at": (tomorrow + timedelta(hours=2)).isoformat(),
    })
    assert response.status_code == 200, response.text
    block_start = tomorrow + timedelta(hours=3)
    block = client.post("/api/admin/blocks", json={"employee_id": worker, "starts_at": block_start.isoformat(),
                        "ends_at": (block_start + timedelta(hours=1)).isoformat(), "reason": "Staff meeting"})
    assert block.status_code == 201, block.text
    assert client.post("/api/bookings", json=booking_body(client_data, starts_at=block_start.isoformat())).status_code == 409
    assert client.post("/api/bookings", json=booking_body(client_data, starts_at=(tomorrow - timedelta(hours=1)).isoformat())).status_code == 422
    view = client.post("/api/track", json={"token": booking.json()["token"]}).json()
    assert view["price"] == 2500
    assert client.delete(f"/api/admin/bookings/{identifier}").status_code == 200
    assert client.delete(f"/api/admin/blocks/{block.json()['id']}").status_code == 200


def test_dispatch_priority_actual_payment_and_csv(client, password, client_data, tomorrow, monkeypatch):
    from app import operations, public
    from app.config import BAKU
    from datetime import datetime
    signed_in(client, password)
    job = client.post("/api/bookings", json=booking_body(client_data)).json()
    worker = client_data["employee"]
    tickets = []
    for number in (1, 2):
        result = client.post("/api/queue", json={"name": "Walk-in Customer", "phone": f"+99450100000{number}",
                                                "service_id": client_data["service"]})
        assert result.status_code == 201, result.text
        tickets.append(result.json())
    assert len({ticket["code"] for ticket in tickets}) == 2
    assert client.post("/api/track", json={"token": tickets[1]["token"]}).json()["position"] == 2
    day = datetime.now(BAKU).date()
    analytics = f"/api/admin/analytics?start={day}&end={tomorrow.date()}"
    report = client.get(analytics).json()
    assert report["projected"] == 2500 and report["actual"] == 0
    now = tomorrow + timedelta(hours=1)
    monkeypatch.setattr(public, "now_utc", lambda: now)
    monkeypatch.setattr(operations, "now_utc", lambda: now)
    chosen = client.post("/api/admin/queue/dispatch", json={"employee_id": worker})
    assert chosen.status_code == 200, chosen.text
    assert chosen.json() == {"kind": "appointment", "id": job["id"]}
    assert client.post("/api/admin/queue/dispatch", json={"employee_id": worker}).status_code == 409
    payment = "/api/admin/payments/appointment/" + job["id"]
    assert client.post(payment, json={"amount": 2200, "method": "cash"}).status_code == 409
    assert client.patch(f"/api/admin/bookings/{job['id']}/status", json={"status": "completed"}).status_code == 200
    assert client.post(payment, json={"amount": 2200, "method": "cash"}).status_code == 201
    assert client.post(payment, json={"amount": 2200, "method": "cash"}).status_code == 409
    report = client.get(analytics).json()
    assert report["actual"] == 2200 and report["projected"] == 0 and report["statuses"]["completed"] == 1
    walk_in = client.post("/api/admin/queue/dispatch", json={"employee_id": worker}).json()
    assert walk_in["kind"] == "ticket"
    assert client.post("/api/track", json={"token": tickets[0]["token"]}).json()["status"] == "serving"
    assert client.patch(f"/api/admin/queue/{walk_in['id']}/status", json={"status": "completed"}).status_code == 200
    exported = client.get(analytics.replace("analytics?", "reports.csv?"))
    assert exported.status_code == 200 and "2200" in exported.text
    assert "+994" not in exported.text
    assert any(event["action"] == "exported" for event in client.get("/api/admin/audit").json()["items"])


def test_admin_staff_can_manage_customers_but_external_tenant_records_are_hidden(client, shop, password, client_data):
    from app.db import run
    with shop.begin() as db:
        other_business = run(db, "INSERT INTO business(slug,name) VALUES ('other-shop','Other shop') RETURNING id").scalar_one()
        other_worker = run(db, """
            INSERT INTO employee(business_id,name) VALUES (:business,'Other Employee') RETURNING id
        """, business=other_business).scalar_one()
    assert client.post("/api/bookings", json=booking_body(client_data, employee_id=str(other_worker))).status_code == 404
    signed_in(client, password, "staff")
    record = {"name": "Customer Record", "phone": "050 211 22 33", "notes": "Calling preference"}
    added = client.post("/api/admin/customers", json=record)
    assert added.status_code == 201, added.text
    assert added.json()["phone"] == "+994502112233"
    assert client.post("/api/admin/customers", json=record).status_code == 409
    updated = client.put("/api/admin/customers/" + added.json()["id"], json={**record, "notes": "Updated"})
    assert updated.status_code == 200 and updated.json()["notes"] == "Updated"
    assert client.get("/api/admin/customers", params={"query": "502112233"}).json()["items"][0]["id"] == added.json()["id"]
