import os
import secrets
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


@pytest.fixture(scope="session")
def test_db():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL instance")
    schema = "sb_test_" + uuid4().hex
    bootstrap = create_engine(url)
    with bootstrap.begin() as connection:
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("ENVIRONMENT", "test")
        patch.setenv("APP_ORIGIN", "http://127.0.0.1:5173")
        patch.setenv("BUSINESS_SLUG", "test-shop")
        patch.setenv("DATABASE_URL", make_url(url).update_query_dict({
            "options": f"-csearch_path={schema}",
        }).render_as_string(hide_password=False))
        from app.auth import rate_engine
        from app.db import engine
        try:
            command.upgrade(Config("alembic.ini"), "head")
            with engine.connect() as connection:
                active = connection.exec_driver_sql("SELECT current_schema()").scalar_one()
                assert active == schema
                assert connection.exec_driver_sql("SELECT to_regclass('business') IS NOT NULL").scalar_one()
            yield engine
        finally:
            engine.dispose()
            rate_engine.dispose()
            with bootstrap.begin() as connection:
                connection.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
            bootstrap.dispose()


@pytest.fixture(scope="session")
def password():
    return secrets.token_urlsafe(24)


@pytest.fixture
def shop(test_db, password):
    from app.cli import create_user, seed_demo
    from app.db import first
    with test_db.begin() as db:
        db.exec_driver_sql("""
            TRUNCATE business,rate_bucket,admin_user,admin_session,work_shift,customer,reservation,
                employee,service,queue_counter,queue_ticket,payment,audit_event,service_category,employee_service,
                expense_category,expense,notification_event,demo_seed_version,employee_photo RESTART IDENTITY
        """)
        seed_demo(db, "owner@example.test", password)
        business = first(db, "SELECT id FROM business WHERE slug='test-shop'")["id"]
        create_user(db, business, "staff@example.test", "staff", password)
    return test_db


@pytest.fixture
def client(shop):
    from app.main import app
    with TestClient(app, headers={"Origin": "http://127.0.0.1:5173"}, client=("127.0.0.1", 52000)) as browser:
        yield browser


@pytest.fixture
def tomorrow(monkeypatch):
    from app import operations, public
    from app.config import BAKU
    day = datetime.now(BAKU).date() + timedelta(days=1)
    now = datetime.combine(day, datetime.min.time(), BAKU) + timedelta(hours=9)
    monkeypatch.setattr(public, "now_utc", lambda: now)
    monkeypatch.setattr(operations, "now_utc", lambda: now)
    return now


@pytest.fixture
def client_data(client, tomorrow):
    catalog = client.get("/api/catalog").json()
    employee = catalog["employees"][0]["id"]
    service = next(item for item in catalog["services"] if item["name_en"] == "Classic haircut")
    return {"employee": employee, "service": service["id"], "price": service["price"],
            "start": (tomorrow + timedelta(hours=1)).isoformat()}


def signed_in(client, password, role="owner"):
    response = client.post("/api/auth/login", json={"email": f"{role}@example.test", "password": password})
    assert response.status_code == 200, response.text
    return response


def booking_body(data, phone="+994501234567", **changes):
    return {"name": "Test Customer", "phone": phone, "employee_id": data["employee"],
            "service_id": data["service"], "starts_at": data["start"], **changes}
