from datetime import date, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from .auth import Staff
from .booking_changes import move_booking, read_booking, set_booking_status
from .config import BAKU
from .db import Business, DB, audit, first, required, rows, run
from .public import create_booking
from .queue import dispatch_next, start_called, ticket_code
from .schemas import BookingIn, BookingStatus, BookingTime, CustomerIn, Dispatch, PaymentIn, TicketStatus
from .scheduling import employee, local_time, lock_employees, now_utc

router = APIRouter(prefix="/admin", tags=["shop operations"])


def date_window(start, end, maximum=93):
    if not 0 <= (end - start).days < maximum or not 1970 <= start.year <= end.year <= 2100:
        raise HTTPException(422, "invalid_date_range")
    return {"start": local_time(start), "end": local_time(end, 1440)}


@router.get("/bookings")
def bookings(start: date, end: date, user: Staff, db: DB, shop: Business):
    return rows(db, """
        SELECT r.id,r.kind,r.status,r.employee_id,r.service_id,r.starts_at,r.ends_at,r.price,r.reason,
            e.name AS employee,s.name_en,s.name_az,c.name AS customer,p.amount AS paid
        FROM reservation r
        JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        LEFT JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
        LEFT JOIN customer c ON (c.business_id,c.id)=(r.business_id,r.customer_id)
        LEFT JOIN payment p ON (p.business_id,p.reservation_id)=(r.business_id,r.id)
        WHERE r.business_id=:business AND r.starts_at<:end AND r.ends_at>:start
        ORDER BY r.starts_at,r.id
    """, business=shop["id"], **date_window(start, end))


@router.post("/bookings", status_code=201)
def add_booking(form: BookingIn, user: Staff, db: DB, shop: Business):
    return create_booking(db, shop["id"], form, user["id"])


@router.patch("/bookings/{identifier}/time")
def reschedule(identifier: UUID, form: BookingTime, user: Staff, db: DB, shop: Business):
    return move_booking(db, shop["id"], identifier, form, user["id"], now_utc())


@router.patch("/bookings/{identifier}/status")
def booking_status(identifier: UUID, form: BookingStatus, user: Staff, db: DB, shop: Business):
    return set_booking_status(db, shop["id"], identifier, user["id"], form.status, now_utc())


@router.delete("/bookings/{identifier}")
def cancel_booking(identifier: UUID, user: Staff, db: DB, shop: Business):
    return set_booking_status(db, shop["id"], identifier, user["id"], "cancelled", now_utc())


@router.get("/queue")
def queue_board(user: Staff, db: DB, shop: Business, day: date | None = None):
    now = now_utc()
    today = now.astimezone(BAKU).date()
    day = day or today
    items = rows(db, """
        SELECT q.id,q.day,q.number,CASE WHEN (q.status='waiting' AND q.day<:today)
            OR (q.status='called' AND q.call_expires_at<=:now)
            THEN 'expired' ELSE q.status END AS status,q.duration,q.price,q.created_at,
            q.employee_id,c.name AS customer,s.name_en,s.name_az,e.name AS employee,p.amount AS paid
        FROM queue_ticket q
        JOIN customer c ON (c.business_id,c.id)=(q.business_id,q.customer_id)
        JOIN service s ON (s.business_id,s.id)=(q.business_id,q.service_id)
        LEFT JOIN employee e ON (e.business_id,e.id)=(q.business_id,q.employee_id)
        LEFT JOIN payment p ON (p.business_id,p.ticket_id)=(q.business_id,q.id)
        WHERE q.business_id=:business AND (q.day=:day OR q.status='serving')
        ORDER BY CASE q.status WHEN 'serving' THEN 0 WHEN 'called' THEN 1 WHEN 'waiting' THEN 2 ELSE 3 END,q.day,q.number
    """, business=shop["id"], day=day, today=today, now=now)
    for item in items:
        item["code"] = ticket_code(item["day"], item["number"])
    return items


@router.post("/queue/dispatch")
def dispatch(form: Dispatch, user: Staff, db: DB, shop: Business):
    business_id = shop["id"]
    lock_employees(db, business_id, form.employee_id)
    employee(db, business_id, form.employee_id)
    result = dispatch_next(db, business_id, form.employee_id, now_utc(), form.mode)
    audit(db, business_id, user["id"], "called" if form.mode == "call" else "started", result["kind"], result["id"])
    return result


@router.patch("/queue/{identifier}/status")
def ticket_status(identifier: UUID, form: TicketStatus, user: Staff, db: DB, shop: Business):
    values = {"business": shop["id"], "id": identifier}
    item = required(first(db, """
        SELECT status,employee_id FROM queue_ticket WHERE business_id=:business AND id=:id
    """, **values))
    if item["employee_id"]:
        lock_employees(db, shop["id"], item["employee_id"])
    current = required(first(db, """
        SELECT status,employee_id FROM queue_ticket WHERE business_id=:business AND id=:id FOR UPDATE
    """, **values))
    transitions = {"waiting": {"cancelled", "skipped"}, "called": {"serving", "cancelled", "skipped"},
                   "serving": {"completed"}}
    if item != current or form.status not in transitions.get(current["status"], ()):
        raise HTTPException(409, "invalid_transition")
    if form.status == "serving":
        start_called(db, shop["id"], identifier, current["employee_id"], now_utc())
    else:
        run(db, "UPDATE queue_ticket SET status=:status,finished_at=now() WHERE business_id=:business AND id=:id",
            **values, status=form.status)
    audit(db, shop["id"], user["id"], "started" if form.status == "serving" else form.status, "ticket", identifier)
    return {"id": identifier, "status": form.status}


@router.post("/payments/{kind}/{identifier}", status_code=201)
def payment(kind: str, identifier: UUID, form: PaymentIn, user: Staff, db: DB, shop: Business):
    business_id = shop["id"]
    if kind == "appointment":
        item = read_booking(db, business_id, identifier, lock=True)
    elif kind == "ticket":
        item = required(first(db, """
            SELECT status FROM queue_ticket WHERE business_id=:business AND id=:id FOR UPDATE
        """, business=business_id, id=identifier))
    else:
        raise HTTPException(404, "not_found")
    if item["status"] != "completed":
        raise HTTPException(409, "payment_requires_completion")
    result = first(db, """
        INSERT INTO payment (business_id,reservation_id,ticket_id,amount,method,recorded_by)
        VALUES (:business,:booking,:ticket,:amount,:method,:actor)
        ON CONFLICT DO NOTHING RETURNING id,amount,method,paid_at
    """, business=business_id, actor=user["id"], booking=identifier if kind == "appointment" else None,
        ticket=identifier if kind == "ticket" else None, **form.model_dump())
    if not result:
        raise HTTPException(409, "payment_already_recorded")
    audit(db, business_id, user["id"], "recorded", "payment", result["id"])
    return result


@router.get("/customers")
def customers(user: Staff, db: DB, shop: Business, query: Annotated[str, Query(max_length=100)] = "",
              offset: Annotated[int, Query(ge=0)] = 0):
    items = rows(db, """
        SELECT id,name,phone,notes,created_at FROM customer WHERE business_id=:business
        AND (strpos(lower(name),lower(:search))>0 OR strpos(phone,:search)>0)
        ORDER BY created_at DESC,id LIMIT 51 OFFSET :offset
    """, business=shop["id"], search=query.strip(), offset=offset)
    return {"items": items[:50], "has_more": len(items) > 50}


@router.post("/customers", status_code=201)
def add_customer(form: CustomerIn, user: Staff, db: DB, shop: Business):
    item = first(db, """
        INSERT INTO customer(business_id,name,phone,notes) VALUES (:business,:name,:phone,:notes)
        RETURNING id,name,phone,notes
    """, business=shop["id"], **form.model_dump())
    audit(db, shop["id"], user["id"], "created", "customer", item["id"])
    return item


@router.put("/customers/{identifier}")
def update_customer(identifier: UUID, form: CustomerIn, user: Staff, db: DB, shop: Business):
    item = required(first(db, """
        UPDATE customer SET name=:name,phone=:phone,notes=:notes WHERE business_id=:business AND id=:id
        RETURNING id,name,phone,notes
    """, business=shop["id"], id=identifier, **form.model_dump()))
    audit(db, shop["id"], user["id"], "updated", "customer", identifier)
    return item
