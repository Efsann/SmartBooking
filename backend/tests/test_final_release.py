from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace

import pytest

from conftest import booking_body, signed_in


def test_call_hold_priority_start_and_expiry(client, client_data, tomorrow, password, monkeypatch):
    from app import operations, public
    signed_in(client, password)
    worker = client_data["employee"]
    booking = client.post("/api/bookings", json=booking_body(client_data)).json()
    now = tomorrow + timedelta(minutes=30)
    monkeypatch.setattr(public, "now_utc", lambda: now)
    monkeypatch.setattr(operations, "now_utc", lambda: now)
    ticket = client.post("/api/queue", json={
        "name": "Confidential walk-in", "phone": "+994501000251", "service_id": client_data["service"],
    }).json()
    dispatch = "/api/admin/queue/dispatch"
    form = {"employee_id": worker, "mode": "call"}
    assert client.post(dispatch, json=form).status_code == 409
    now = tomorrow + timedelta(hours=1)
    assert client.post(dispatch, json=form).json()["detail"] == "appointment_priority"
    assert client.post(dispatch, json={"employee_id": worker}).json()["id"] == booking["id"]
    assert client.patch(f"/api/admin/bookings/{booking['id']}/status", json={"status": "completed"}).status_code == 200
    called = client.post(dispatch, json=form)
    assert called.status_code == 200 and called.json()["status"] == "called", called.text
    board = client.get("/api/queue/board")
    assert board.json()["called"] == [ticket["code"]]
    assert all(secret not in board.text for secret in (ticket["token"], "+994501000251", "Confidential walk-in"))
    assert client.post("/api/track", json={"token": ticket["token"]}).json()["status"] == "called"
    assert client.post(dispatch, json=form).json()["detail"] == "employee_busy"
    path = f"/api/admin/queue/{called.json()['id']}/status"
    assert client.patch(path, json={"status": "serving"}).status_code == 200
    assert client.patch(path, json={"status": "completed"}).status_code == 200
    next_ticket = client.post("/api/queue", json={
        "name": "Another walk-in", "phone": "+994501000252", "service_id": client_data["service"],
    }).json()
    called = client.post(dispatch, json=form).json()
    now += timedelta(minutes=6)
    assert client.get("/api/queue/board").json()["called"] == []
    assert client.post("/api/track", json={"token": next_ticket["token"]}).json()["status"] == "expired"
    assert client.patch(f"/api/admin/queue/{called['id']}/status", json={"status": "serving"}).status_code == 409


def test_employee_photo_access_and_size(client, client_data, password):
    import base64
    photo = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2uQAAAAASUVORK5CYII=")
    employee = client_data["employee"]
    admin = f"/api/admin/employees/{employee}/photo"
    public = f"/api/employee-photos/{employee}"
    png = {"Content-Type": "image/png"}
    assert client.put(admin, content=photo, headers=png).status_code == 401
    signed_in(client, password, "staff")
    assert client.put(admin, content=photo, headers=png).status_code == 403
    signed_in(client, password)
    assert client.put(admin, content=b"<svg>invalid</svg>", headers=png).status_code == 422
    assert client.put(admin, content=photo + bytes(205000), headers=png).status_code == 413
    assert client.put(admin, content=photo, headers=png).status_code == 200
    image = client.get(public)
    assert image.content == photo and image.headers["content-type"] == "image/png"
    assert client.delete(admin).status_code == 200
    assert client.get(public).status_code == 404


def test_demo_curates_only_known_examples_and_production_rejects_demo(shop, monkeypatch):
    from app import demo_release, demo_upgrade
    from app.db import active_business, run
    with shop.begin() as db:
        run(db, "UPDATE service SET price=3344 WHERE name_en='Classic haircut'")
        assert demo_upgrade.seed_product_demo(db)
        run(db, """
            INSERT INTO employee_service(business_id,employee_id,service_id)
            SELECT e.business_id,e.id,s.id FROM employee e JOIN service s USING (business_id)
            WHERE e.name='Fidan Safarli' AND s.name_en='Brow shaping'
        """)
        assert demo_release.curate_demo(db)
        assert not demo_release.curate_demo(db)
        assert run(db, "SELECT price FROM service WHERE name_en='Classic haircut'").scalar_one() == 3344
        assert run(db, """
            SELECT count(*) FROM employee_service es JOIN employee e ON e.id=es.employee_id
            JOIN service s ON s.id=es.service_id WHERE e.name='Aylin Mammadova' AND s.name_en='Beard trim'
        """).scalar_one() == 0
        assert run(db, """
            SELECT count(*) FROM employee_service es JOIN employee e ON e.id=es.employee_id
            JOIN service s ON s.id=es.service_id WHERE e.name='Fidan Safarli' AND s.name_en='Brow shaping'
        """).scalar_one() == 0
        production = SimpleNamespace(production=True, business_slug="test-shop")
        assert active_business(db, production) is None
        monkeypatch.setattr(demo_release, "settings", lambda: production)
        with pytest.raises(ValueError):
            demo_release.curate_demo(db)


def test_dashboard_insights_are_owner_only_and_use_reservations(client, client_data, tomorrow, password):
    signed_in(client, password, "staff")
    query = {"start": tomorrow.date(), "end": tomorrow.date()}
    path = "/api/admin/dashboard/insights"
    assert client.get(path, params=query).status_code == 403
    signed_in(client, password)
    assert client.post("/api/bookings", json=booking_body(client_data)).status_code == 201
    data = client.get(path, params=query).json()
    assert data["bookings"] == 1 and data["actual"] == 0 and data["projected"] == client_data["price"]
    assert data["statuses"] == [{"status": "pending", "total": 1}]
    assert data["popular"][0]["id"] == client_data["service"]
    assert data["employees"][0]["id"] == client_data["employee"]


def test_concurrent_queue_dispatch_assigns_a_ticket_once(client, client_data, password):
    signed_in(client, password)
    created = client.post("/api/queue", json={
        "name": "Concurrent walk-in", "phone": "+994501000254", "service_id": client_data["service"],
    })
    assert created.status_code == 201, created.text
    employees = client.get("/api/catalog").json()["employees"][:2]
    ready = Barrier(2)

    def dispatch(worker):
        ready.wait(timeout=5)
        return client.post("/api/admin/queue/dispatch", json={"employee_id": worker["id"], "mode": "call"})

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(dispatch, employees))
    assert sorted(response.status_code for response in responses) == [200, 409]
    [item] = [response.json() for response in responses if response.is_success]
    assert client.patch(f"/api/admin/queue/{item['id']}/status", json={"status": "skipped"}).status_code == 200
    assert client.post("/api/track", json={"token": created.json()["token"]}).json()["status"] == "skipped"
