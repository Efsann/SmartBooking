import json
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from .auth import Owner, Staff, hasher
from .config import BAKU, settings
from .db import Business, DB, audit, first, required, rows, run
from .operations import date_window
from .public import PROFILE_FIELDS, business_profile
from .queue import employee_capacity
from .scheduling import now_utc
from .schemas import BusinessProfileIn, NotificationsIn, StaffAccountEdit, StaffAccountIn

router = APIRouter(prefix="/admin", tags=["workspace"])
Offset = Annotated[int, Query(ge=0, le=1000000)]
ReservationStatus = Literal["pending", "confirmed", "serving", "completed", "cancelled", "no_show"]


@router.get("/dashboard")
def dashboard(user: Staff, db: DB, shop: Business):
    now = now_utc()
    day = now.astimezone(BAKU).date()
    scope = {"business": shop["id"], "day": day, "now": now, **date_window(day, day)}
    totals = first(db, """
        SELECT
          (SELECT COALESCE(sum(amount),0) FROM payment
           WHERE business_id=:business AND paid_at>=:start AND paid_at<:end) AS actual,
          (SELECT COALESCE(sum(amount),0) FROM payment
           WHERE business_id=:business AND paid_at>=
             (date_trunc('week',timezone('Asia/Baku',CAST(:now AS timestamptz))) AT TIME ZONE 'Asia/Baku')
           AND paid_at<:end) AS week_actual,
          (SELECT COALESCE(sum(amount),0) FROM payment
           WHERE business_id=:business AND paid_at>=
             (date_trunc('month',timezone('Asia/Baku',CAST(:now AS timestamptz))) AT TIME ZONE 'Asia/Baku')
           AND paid_at<:end) AS month_actual,
          (SELECT COALESCE(sum(price),0) FROM reservation WHERE business_id=:business AND kind='appointment'
           AND starts_at>=:start AND starts_at<:end AND ends_at>:now
           AND status IN ('pending','confirmed','serving')) AS projected,
          (SELECT count(*) FROM reservation WHERE business_id=:business AND kind='appointment' AND status='completed'
           AND finished_at>=:start AND finished_at<:end) AS completed,
          (SELECT count(*) FROM reservation WHERE business_id=:business AND kind='appointment' AND status='cancelled'
           AND starts_at>=:start AND starts_at<:end) AS cancelled,
          (SELECT count(*) FROM queue_ticket WHERE business_id=:business AND day=:day AND status='waiting') AS waiting,
          (SELECT count(*) FROM reservation WHERE business_id=:business AND kind='appointment'
           AND status IN ('pending','confirmed') AND starts_at>=:now) AS upcoming_total
    """, **scope)
    if user["role"] != "owner":
        for key in ("actual", "projected", "week_actual", "month_actual"):
            del totals[key]
    upcoming = rows(db, """
        SELECT r.id,r.starts_at,r.status,e.name AS employee,s.name_en,s.name_az,c.name AS customer
        FROM reservation r JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
        JOIN customer c ON (c.business_id,c.id)=(r.business_id,r.customer_id)
        WHERE r.business_id=:business AND r.status IN ('pending','confirmed') AND r.starts_at>=:now
        ORDER BY r.starts_at,r.id LIMIT 8
    """, **scope)
    return {"day": day, **totals, "upcoming": upcoming, "employees": employee_capacity(db, shop["id"], now)}


@router.get("/reservations")
def reservation_list(start: date, end: date, user: Staff, db: DB, shop: Business,
                     query: Annotated[str, Query(max_length=100)] = "", status: ReservationStatus | None = None,
                     employee_id: UUID | None = None, offset: Offset = 0):
    items = rows(db, """
        SELECT r.id,r.kind,r.status,r.employee_id,r.service_id,r.starts_at,r.ends_at,r.price,
            e.name AS employee,s.name_en,s.name_az,c.name AS customer,p.amount AS paid
        FROM reservation r
        JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
        JOIN customer c ON (c.business_id,c.id)=(r.business_id,r.customer_id)
        LEFT JOIN payment p ON (p.business_id,p.reservation_id)=(r.business_id,r.id)
        WHERE r.business_id=:business AND r.kind='appointment' AND r.starts_at>=:start AND r.starts_at<:end
          AND (CAST(:status AS text) IS NULL OR r.status=:status)
          AND (CAST(:employee AS uuid) IS NULL OR r.employee_id=:employee)
          AND strpos(lower(concat_ws(' ',c.name,c.phone,e.name,s.name_en,s.name_az)),lower(:search))>0
        ORDER BY r.starts_at DESC,r.id LIMIT 51 OFFSET :offset
    """, business=shop["id"], status=status, employee=employee_id, search=query.strip(),
        offset=offset, **date_window(start, end, maximum=366))
    return {"items": items[:50], "has_more": len(items) > 50}


@router.get("/customers/{identifier}/history")
def customer_history(identifier: UUID, user: Staff, db: DB, shop: Business, offset: Offset = 0):
    reference = {"business": shop["id"], "id": identifier}
    customer = required(first(db, "SELECT id,name FROM customer WHERE business_id=:business AND id=:id", **reference))
    items = rows(db, """
        SELECT * FROM (
          SELECT r.id,'appointment' AS kind,r.starts_at AS happened_at,r.status,s.name_en,s.name_az,
                 r.price,p.amount AS paid,p.method,p.paid_at
          FROM reservation r JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
          LEFT JOIN payment p ON (p.business_id,p.reservation_id)=(r.business_id,r.id)
          WHERE r.business_id=:business AND r.customer_id=:id
          UNION ALL
          SELECT q.id,'ticket',q.created_at,
              CASE WHEN (q.status='waiting' AND q.day<CAST(timezone('Asia/Baku',now()) AS date))
                    OR (q.status='called' AND q.call_expires_at<=now())
                THEN 'expired' ELSE q.status END,
              s.name_en,s.name_az,q.price,p.amount,p.method,p.paid_at
          FROM queue_ticket q JOIN service s ON (s.business_id,s.id)=(q.business_id,q.service_id)
          LEFT JOIN payment p ON (p.business_id,p.ticket_id)=(q.business_id,q.id)
          WHERE q.business_id=:business AND q.customer_id=:id
        ) AS history ORDER BY happened_at DESC,id LIMIT 51 OFFSET :offset
    """, **reference, offset=offset)
    return {"customer": customer, "items": items[:50], "has_more": len(items) > 50}


@router.get("/profile")
def read_profile(user: Owner, db: DB, shop: Business):
    return business_profile(db, shop["id"])


@router.put("/profile")
def edit_profile(form: BusinessProfileIn, user: Owner, db: DB, shop: Business):
    data = form.model_dump(mode="json")
    data["opening_hours"] = json.dumps(data["opening_hours"])
    data["website"] = data["website"] or ""
    data["social_url"] = data["social_url"] or ""
    result = first(db, f"""
        UPDATE business SET name=:name,address=:address,phone=:phone,website=:website,social_url=:social_url,
            description_en=:description_en,description_az=:description_az,opening_hours=CAST(:opening_hours AS jsonb)
        WHERE id=:business RETURNING {PROFILE_FIELDS}
    """, business=shop["id"], **data)
    audit(db, shop["id"], user["id"], "updated", "business", shop["id"])
    return result


@router.get("/accounts")
def accounts(user: Owner, db: DB, shop: Business, offset: Offset = 0):
    items = rows(db, """
        SELECT id,email,role,active FROM admin_user WHERE business_id=:business
        AND role='staff' ORDER BY email,id LIMIT 51 OFFSET :offset
    """, business=shop["id"], offset=offset)
    return {"items": items[:50], "has_more": len(items) > 50}


@router.post("/accounts", status_code=201)
def add_account(form: StaffAccountIn, user: Owner, db: DB, shop: Business):
    item = first(db, """
        INSERT INTO admin_user(business_id,email,password_hash,role)
        VALUES (:business,:email,:password,'staff') RETURNING id,email,role,active
    """, business=shop["id"], email=form.email.lower(), password=hasher.hash(form.password.get_secret_value()))
    audit(db, shop["id"], user["id"], "created", "staff_account", item["id"])
    return item


@router.patch("/accounts/{identifier}")
def edit_account(identifier: UUID, form: StaffAccountEdit, user: Owner, db: DB, shop: Business):
    values = {"business": shop["id"], "id": identifier}
    item = required(first(db, """
        UPDATE admin_user SET email=:email,active=:active,password_hash=COALESCE(:password,password_hash)
        WHERE business_id=:business AND id=:id AND role='staff' RETURNING id,email,role,active
    """, **values, email=form.email.lower(), active=form.active,
        password=hasher.hash(form.password.get_secret_value()) if form.password else None))
    run(db, "DELETE FROM admin_session WHERE business_id=:business AND user_id=:id", **values)
    audit(db, shop["id"], user["id"], "updated", "staff_account", identifier)
    return item


@router.get("/notifications")
def notifications(user: Owner, db: DB, shop: Business, offset: Offset = 0):
    business_id = shop["id"]
    preferences = first(db, "SELECT notify_bookings,notify_queue FROM business WHERE id=:business", business=business_id)
    items = rows(db, """
        SELECT id,kind,status,created_at FROM notification_event WHERE business_id=:business
        ORDER BY created_at DESC,id LIMIT 51 OFFSET :offset
    """, business=business_id, offset=offset)
    return {**preferences, "configured": bool(settings().telegram_bot_token),
            "items": items[:50], "has_more": len(items) > 50}


@router.put("/notifications")
def notification_preferences(form: NotificationsIn, user: Owner, db: DB, shop: Business):
    row = first(db, """
        UPDATE business SET notify_bookings=:notify_bookings,notify_queue=:notify_queue
        WHERE id=:business RETURNING notify_bookings,notify_queue
    """, business=shop["id"], **form.model_dump())
    audit(db, shop["id"], user["id"], "updated", "notifications", shop["id"])
    return row
