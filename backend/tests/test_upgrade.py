from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import booking_body, signed_in


def test_public_private_changes_require_token_and_qualified_specialist(client, client_data, tomorrow, password):
    signed_in(client, password)
    workers = client.get("/api/admin/employees").json()
    other = next(item for item in workers if item["id"] != client_data["employee"])
    result = client.put(f"/api/admin/employees/{other['id']}", json={
        "name": other["name"], "title": other["title"], "service_ids": [],
    })
    assert result.status_code == 200, result.text
    forbidden = client.post("/api/bookings", json=booking_body(client_data, employee_id=other["id"]))
    assert forbidden.status_code == 422 and forbidden.json()["detail"] == "specialist_not_qualified"
    assert client.get("/api/availability", params={
        "employee_id": other["id"], "service_id": client_data["service"], "day": tomorrow.date(),
    }).json() == {"slots": []}
    created = client.post("/api/bookings", json=booking_body(client_data))
    assert created.status_code == 201
    token = created.json()["token"]
    assert client.post("/api/track/reschedule", json={
        "token": "X" * 43, "employee_id": client_data["employee"], "starts_at": client_data["start"],
    }).status_code == 404
    assert client.post("/api/track/cancel", json={"token": token},
                       headers={"Origin": "https://different.test"}).status_code == 403
    target = (tomorrow + timedelta(hours=2)).isoformat()
    assert client.post("/api/track/reschedule", json={
        "token": token, "employee_id": other["id"], "starts_at": target,
    }).status_code == 422
    slots = client.post("/api/track/availability", json={
        "token": token, "employee_id": client_data["employee"], "day": tomorrow.date().isoformat(),
    })
    assert client_data["start"] in slots.json()["slots"], slots.text
    moved = client.post("/api/track/reschedule", json={
        "token": token, "employee_id": client_data["employee"], "starts_at": target,
    })
    assert moved.status_code == 200 and moved.json()["price"] == client_data["price"]
    body = moved.json()
    assert body["can_manage"] and "phone" not in body and "+994" not in moved.text
    cancel = client.post("/api/track/cancel", json={"token": token})
    assert cancel.json()["status"] == "cancelled"
    assert client.post("/api/track/cancel", json={"token": token}).status_code == 409


def test_queue_dispatch_and_public_board_exclude_private_information(client, client_data, tomorrow, password):
    signed_in(client, password)
    ticket = client.post("/api/queue", json={"name": "Private Queue Name", "phone": "+994501565432",
                                            "service_id": client_data["service"]})
    assert ticket.status_code == 201, ticket.text
    worker = client.get("/api/admin/employees").json()[0]
    assert client.put(f"/api/admin/employees/{worker['id']}", json={
        "name": worker["name"], "service_ids": [],
    }).status_code == 200
    assert client.post("/api/admin/queue/dispatch", json={"employee_id": worker["id"]}).status_code == 409
    public = client.get("/api/queue/board")
    assert public.status_code == 200 and public.json()["waiting"] == [ticket.json()["code"]]
    assert "Private Queue Name" not in public.text and "+994501565432" not in public.text
    for employee in client.get("/api/admin/employees").json():
        assert client.put(f"/api/admin/employees/{employee['id']}", json={
            "name": employee["name"], "service_ids": [],
        }).status_code == 200
    assert client.get("/api/queue").json()["accepting"] is False
    assert client.post("/api/track", json={"token": ticket.json()["token"]}).json()["estimated_minutes"] is None


def test_category_profile_and_owner_only_accounts(client, client_data, password):
    from app.main import app
    signed_in(client, password)
    category = client.post("/api/admin/categories", json={"name_en": "Test styling", "name_az": "Test saç forması"})
    assert category.status_code == 201
    category_id = category.json()["id"]
    item = client.put("/api/admin/services/" + client_data["service"], json={
        "name_en": "Classic haircut", "name_az": "Klassik saç kəsimi", "duration": 30, "price": 2500,
        "category_id": category_id, "description_en": "A classic cut.", "description_az": "Klassik kəsim.",
    })
    assert item.status_code == 200, item.text
    profile = client.put("/api/admin/profile", json={
        "name": "Test Studio", "phone": "+994501000001", "website": "https://salon.example.test",
        "opening_hours": [{"weekday": 0, "starts": 540, "ends": 1080}],
    })
    assert profile.status_code == 200, profile.text
    assert client.get("/api/catalog").json()["profile"]["name"] == "Test Studio"
    assert client.delete("/api/admin/categories/" + category_id).status_code == 200
    assert next(item for item in client.get("/api/catalog").json()["services"]
                if item["id"] == client_data["service"])["category_id"] is None
    form = {"email": "new-staff@example.test", "password": password}
    created = client.post("/api/admin/accounts", json=form)
    assert created.status_code == 201 and "password" not in created.text
    with TestClient(app, headers={"Origin": "http://127.0.0.1:5173"}, client=("127.0.0.1", 52002)) as staff:
        assert staff.post("/api/auth/login", json=form).status_code == 200
        assert staff.get("/api/admin/accounts").status_code == 403
        assert staff.get("/api/admin/dashboard").status_code == 200
        assert "actual" not in staff.get("/api/admin/dashboard").json()
        assert client.patch("/api/admin/accounts/" + created.json()["id"], json={
            "email": form["email"], "active": False,
        }).status_code == 200
        assert staff.get("/api/auth/me").status_code == 401


def test_expenses_reconcile_actual_forecast_and_customer_history(client, shop, client_data, tomorrow, password):
    from app.db import run
    signed_in(client, password)
    created = client.post("/api/bookings", json=booking_body(client_data))
    assert created.status_code == 201
    reservation = created.json()["id"]
    day = tomorrow.date()
    with shop.begin() as db:
        run(db, "UPDATE reservation SET status='completed',finished_at=:time WHERE id=:id",
            time=tomorrow, id=reservation)
        run(db, """
            INSERT INTO payment(business_id,reservation_id,amount,method,recorded_by,paid_at)
            SELECT business_id,:id,2300,'card',id,:time FROM admin_user WHERE role='owner' LIMIT 1
        """, id=reservation, time=tomorrow)
    forecast = client.post("/api/bookings", json=booking_body(client_data, starts_at=(tomorrow + timedelta(hours=2)).isoformat()))
    assert forecast.status_code == 201
    category = client.post("/api/admin/expense-categories", json={"name": "Supplies"}).json()["id"]
    data = {"category_id": category, "day": day.isoformat(), "amount": 125, "description": "Supplies used"}
    entry = client.post("/api/admin/expenses", json=data)
    assert entry.status_code == 201
    expense_id = entry.json()["id"]
    assert client.put("/api/admin/expenses/" + expense_id, json={**data, "amount": 300}).status_code == 200
    assert client.delete("/api/admin/expense-categories/" + category).status_code == 409
    period = {"start": day, "end": day, "period": "week"}
    report = client.get("/api/admin/finance", params=period)
    assert report.status_code == 200, report.text
    totals = report.json()
    assert (totals["actual"], totals["projected"], totals["expenses"], totals["net"]) == (2300, 2500, 300, 2000)
    assert totals["methods"] == [{"method": "card", "amount": 2300, "payments": 1}]
    assert totals["services"][0]["amount"] == totals["employees"][0]["amount"] == 2300
    csv = client.get("/api/admin/finance.csv", params=period)
    assert csv.status_code == 200 and "2300,2500,300,2000" in csv.text
    customer = client.get("/api/admin/customers").json()["items"][0]
    history = client.get("/api/admin/customers/" + customer["id"] + "/history")
    assert history.status_code == 200 and any(item["paid"] == 2300 for item in history.json()["items"])
    notifications = client.get("/api/admin/notifications").json()
    assert [item["status"] for item in notifications["items"]] == ["disabled", "disabled"]
    assert client.delete("/api/admin/expenses/" + expense_id).status_code == 200
    assert client.delete("/api/admin/expense-categories/" + category).status_code == 200


def test_demo_seed_keeps_existing_services_and_is_idempotent(shop, monkeypatch):
    from types import SimpleNamespace
    from app import demo_upgrade
    from app.db import run

    with shop.begin() as db:
        run(db, "UPDATE service SET price=3344 WHERE name_en='Classic haircut'")
        assert demo_upgrade.seed_product_demo(db) is True
        assert demo_upgrade.seed_product_demo(db) is False
        assert run(db, "SELECT price FROM service WHERE name_en='Classic haircut'").scalar_one() == 3344
        for table, minimum in (("service_category", 4), ("service", 19), ("employee", 9), ("reservation", 12),
                               ("payment", 6), ("expense", 3), ("queue_ticket", 3)):
            assert run(db, f"SELECT count(*) FROM {table}").scalar_one() >= minimum
        monkeypatch.setattr(demo_upgrade, "settings", lambda: SimpleNamespace(production=True))
        with pytest.raises(ValueError):
            demo_upgrade.seed_product_demo(db)
