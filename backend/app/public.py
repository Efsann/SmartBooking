from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException

from .auth import new_token, token_hash
from .booking_changes import can_manage, move_booking, set_booking_status
from .config import BAKU
from .db import Business, DB, audit, first, required, rows, run
from .notifications import enqueue_notification
from .queue import DAILY_WAITING_LIMIT, employee_capacity, queue_estimates, ticket_code, waiting_tickets
from .schemas import BookingIn, TicketIn, Track, TrackAvailability, TrackReschedule
from .scheduling import (BOOKING_DAYS, available_slots, employee, find_customer, lock_employees,
                         now_utc, require_qualification, service, validate_slot)

router = APIRouter(tags=["public"])
PROFILE_FIELDS = "name,address,phone,website,social_url,description_en,description_az,opening_hours"


def business_profile(db, business_id):
    return required(first(db, f"SELECT {PROFILE_FIELDS} FROM business WHERE id=:id", id=business_id))


@router.get("/catalog")
def catalog(db: DB, shop: Business):
    business_id = shop["id"]
    workers = rows(db, """
        SELECT e.id,e.name,e.title,e.title_az,e.bio_en,e.bio_az,
            EXISTS (SELECT 1 FROM employee_photo p WHERE (p.business_id,p.employee_id)=(e.business_id,e.id)) AS has_photo,
            ARRAY(SELECT es.service_id FROM employee_service es WHERE es.business_id=e.business_id
                AND es.employee_id=e.id ORDER BY es.service_id) AS service_ids
        FROM employee e WHERE e.business_id=:id AND e.active ORDER BY e.name,e.id
    """, id=business_id)
    schedules = {}
    for shift in rows(db, """
        SELECT employee_id,weekday,starts,ends FROM work_shift
        WHERE business_id=:id ORDER BY weekday,starts
    """, id=business_id):
        schedules.setdefault(shift.pop("employee_id"), []).append(shift)
    for worker in workers:
        worker["working_hours"] = schedules.get(worker["id"], [])
    return {
        "name": shop["name"], "demo": shop["demo"], "timezone": "Asia/Baku",
        "booking_days": BOOKING_DAYS,
        "profile": business_profile(db, business_id),
        "employees": workers,
        "categories": rows(db, """
            SELECT id,slug,name_en,name_az FROM service_category WHERE business_id=:id ORDER BY name_en,id
        """, id=business_id),
        "services": rows(db, """
            SELECT id,name_en,name_az,description_en,description_az,category_id,duration,price FROM service
            WHERE business_id=:id AND active ORDER BY name_en,id
        """, id=business_id),
    }


@router.get("/availability")
def availability(employee_id: UUID, service_id: UUID, day: date,
                 db: DB, shop: Business):
    return {"slots": available_slots(db, shop["id"], employee_id, service_id, day, now_utc())}


def create_booking(db, business_id, form, actor=None):
    lock_employees(db, business_id, form.employee_id)
    employee(db, business_id, form.employee_id)
    offering = service(db, business_id, form.service_id, lock=True)
    require_qualification(db, business_id, form.employee_id, form.service_id)
    now = now_utc()
    end = validate_slot(db, business_id, form.employee_id, form.starts_at,
                        timedelta(minutes=offering["duration"]), now)
    customer_id = find_customer(db, business_id, form)
    secret = new_token()
    item = first(db, """
        INSERT INTO reservation (business_id,employee_id,customer_id,service_id,kind,status,
                                 starts_at,ends_at,price,tracking_hash)
        VALUES (:business,:employee,:customer,:service,'appointment',:status,:starts,:ends,:price,:digest)
        RETURNING id,status,starts_at,ends_at,price
    """, business=business_id, employee=form.employee_id, customer=customer_id, service=form.service_id,
        status="confirmed" if actor else "pending", starts=form.starts_at, ends=end,
        price=offering["price"], digest=token_hash(secret))
    audit(db, business_id, actor, "created", "appointment", item["id"])
    return {**item, "token": secret}


@router.post("/bookings", status_code=201)
def book(form: BookingIn, tasks: BackgroundTasks, db: DB, shop: Business):
    result = create_booking(db, shop["id"], form)
    date_label = form.starts_at.astimezone(BAKU).strftime("%Y-%m-%d %H:%M")
    enqueue_notification(db, tasks, shop["id"], "appointment",
                         f"New SmartBooking appointment at {date_label} (Asia/Baku).")
    return result


@router.get("/queue")
def queue_summary(db: DB, shop: Business):
    business_id = shop["id"]
    now = now_utc()
    day = now.astimezone(BAKU).date()
    waiting = waiting_tickets(db, business_id, day)
    candidates = rows(db, """
        SELECT id,id AS service_id,duration,true AS candidate FROM service WHERE business_id=:business AND active
    """, business=business_id)
    projected = queue_estimates(db, business_id, now, waiting, candidates)
    estimate = min((projected[item["id"]] for item in candidates if projected[item["id"]] is not None), default=None)
    serving = run(db, """
        SELECT count(*) FROM queue_ticket WHERE business_id=:business AND status='serving'
    """, business=business_id).scalar_one()
    return {"waiting": len(waiting), "serving": serving, "estimated_minutes": estimate,
            "accepting": estimate is not None and len(waiting) < DAILY_WAITING_LIMIT}


@router.post("/queue", status_code=201)
def join_queue(form: TicketIn, tasks: BackgroundTasks, db: DB, shop: Business):
    business_id = shop["id"]
    run(db, "SELECT pg_advisory_xact_lock(hashtextextended(CAST(:id AS text), 0))", id=business_id)
    offering = service(db, business_id, form.service_id, lock=True)
    now = now_utc()
    day = now.astimezone(BAKU).date()
    waiting = waiting_tickets(db, business_id, day)
    if len(waiting) >= DAILY_WAITING_LIMIT:
        raise HTTPException(409, "queue_closed")
    estimate = queue_estimates(db, business_id, now, waiting, [{
        "id": None, "service_id": offering["id"], "duration": offering["duration"], "candidate": True,
    }])[None]
    if estimate is None:
        raise HTTPException(409, "queue_closed")
    customer_id = find_customer(db, business_id, form)
    run(db, """
        UPDATE queue_ticket SET status='expired',finished_at=:now WHERE business_id=:business
        AND customer_id=:customer AND status='called' AND call_expires_at<=:now
    """, business=business_id, customer=customer_id, now=now)
    number = run(db, """
        INSERT INTO queue_counter(business_id,day,last_number) VALUES (:business,:day,1)
        ON CONFLICT (business_id,day) DO UPDATE SET last_number=queue_counter.last_number+1
        RETURNING last_number
    """, business=business_id, day=day).scalar_one()
    secret = new_token()
    item = first(db, """
        INSERT INTO queue_ticket (business_id,customer_id,service_id,day,number,status,duration,price,tracking_hash)
        VALUES (:business,:customer,:service,:day,:number,'waiting',:duration,:price,:digest)
        RETURNING id,status
    """, business=business_id, customer=customer_id, service=form.service_id, day=day, number=number,
        duration=offering["duration"], price=offering["price"], digest=token_hash(secret))
    audit(db, business_id, None, "joined", "ticket", item["id"])
    code = ticket_code(day, number)
    enqueue_notification(db, tasks, business_id, "ticket", f"New SmartBooking walk-in ticket {code}.")
    return {"kind": "ticket", "code": code, "status": item["status"], "token": secret,
            "estimated_minutes": estimate}


@router.post("/track")
def track(form: Track, db: DB, shop: Business):
    business_id = shop["id"]
    digest = token_hash(form.token)
    appointment = first(db, """
        SELECT r.status,r.starts_at,r.ends_at,r.price,r.employee_id,r.service_id,s.name_en,s.name_az,e.name AS employee
        FROM reservation r JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
        JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        WHERE r.business_id=:business AND r.tracking_hash=:digest
    """, business=business_id, digest=digest)
    if appointment:
        return {"kind": "appointment", **appointment, "can_manage": can_manage(appointment, now_utc())}
    ticket = first(db, """
        SELECT q.id,q.day,q.number,q.status,q.call_expires_at,s.name_en,s.name_az,e.name AS employee
        FROM queue_ticket q JOIN service s ON (s.business_id,s.id)=(q.business_id,q.service_id)
        LEFT JOIN employee e ON (e.business_id,e.id)=(q.business_id,q.employee_id)
        WHERE q.business_id=:business AND q.tracking_hash=:digest
    """, business=business_id, digest=digest)
    if not ticket:
        raise HTTPException(404, "tracking_not_found")
    now = now_utc()
    estimate = position = None
    if ticket["status"] == "called" and ticket["call_expires_at"] <= now:
        ticket["status"] = "expired"
    if ticket["status"] == "waiting":
        if ticket["day"] < now.astimezone(BAKU).date():
            ticket["status"] = "expired"
        else:
            waiting = waiting_tickets(db, business_id, ticket["day"])
            position = next((index for index, row in enumerate(waiting, 1) if row["id"] == ticket["id"]), None)
            estimate = queue_estimates(db, business_id, now, waiting).get(ticket["id"])
    return {"kind": "ticket", "code": ticket_code(ticket["day"], ticket["number"]),
            "estimated_minutes": estimate, "position": position,
            **{key: ticket[key] for key in ("status", "name_en", "name_az", "employee")}}


def tracked_booking(db, business_id, token):
    return required(first(db, """
        SELECT id,starts_at,ends_at,status,service_id FROM reservation
        WHERE business_id=:business AND tracking_hash=:digest AND kind='appointment'
    """, business=business_id, digest=token_hash(token)), "tracking_not_found")


@router.post("/track/availability")
def tracking_availability(form: TrackAvailability, db: DB, shop: Business):
    booking = tracked_booking(db, shop["id"], form.token)
    now = now_utc()
    if not can_manage(booking, now):
        raise HTTPException(409, "invalid_transition")
    return {"slots": available_slots(
        db, shop["id"], form.employee_id, booking["service_id"], form.day, now,
        duration=booking["ends_at"] - booking["starts_at"], exclude=booking["id"],
    )}


@router.post("/track/reschedule")
def tracking_reschedule(form: TrackReschedule, db: DB, shop: Business):
    booking = tracked_booking(db, shop["id"], form.token)
    move_booking(db, shop["id"], booking["id"], form, None, now_utc())
    return track(form, db, shop)


@router.post("/track/cancel")
def tracking_cancel(form: Track, db: DB, shop: Business):
    booking = tracked_booking(db, shop["id"], form.token)
    set_booking_status(db, shop["id"], booking["id"], None, "cancelled", now_utc())
    return track(form, db, shop)


@router.get("/queue/board")
def public_queue_board(db: DB, shop: Business):
    now = now_utc()
    day = now.astimezone(BAKU).date()
    tickets = rows(db, """
        SELECT day,number,status FROM queue_ticket WHERE business_id=:business AND
          ((day=:day AND status='waiting') OR status='serving'
           OR (status='called' AND call_expires_at>:now) OR
           (status='completed' AND finished_at>:recent))
        ORDER BY CASE WHEN status='waiting' THEN created_at ELSE finished_at END DESC NULLS LAST,number DESC
    """, business=shop["id"], day=day, now=now, recent=now - timedelta(minutes=90))
    waiting = sorted((item for item in tickets if item["status"] == "waiting"), key=lambda item: item["number"])
    projections = queue_estimates(db, shop["id"], now, waiting_tickets(db, shop["id"], day))
    return {
        "waiting": [ticket_code(item["day"], item["number"]) for item in waiting],
        "called": [ticket_code(item["day"], item["number"]) for item in tickets if item["status"] == "called"],
        "serving": [ticket_code(item["day"], item["number"]) for item in tickets if item["status"] == "serving"],
        "completed": [ticket_code(item["day"], item["number"]) for item in tickets if item["status"] == "completed"][:8],
        "employees": employee_capacity(db, shop["id"], now),
        "estimated_minutes": next((value for value in projections.values() if value is not None), None),
        "business": shop["name"],
    }
