import math
from datetime import timedelta

from fastapi import HTTPException

from .config import BAKU
from .db import first, required, rows, run
from .scheduling import busy_ranges, local_time, shift_windows

DAILY_WAITING_LIMIT = 200
CALL_MINUTES = 5


def ticket_code(day, number):
    return f"{day:%Y%m%d}-Q{number:03}"


def next_gap(windows, busy, current, duration):
    for left, right in windows:
        candidate = max(left, current)
        for start, end in busy:
            if candidate + duration <= start:
                break
            if start < candidate + duration and candidate < end:
                candidate = end
        if candidate + duration <= right:
            return candidate
    return None


def waiting_tickets(db, business_id, day):
    return rows(db, """
        SELECT id,number,duration,service_id FROM queue_ticket WHERE business_id=:business AND day=:day
        AND status='waiting' ORDER BY number
    """, business=business_id, day=day)


def queue_estimates(db, business_id, now, waiting, candidates=()):
    day = now.astimezone(BAKU).date()
    workers = rows(db, """
        SELECT e.id,array_agg(es.service_id) AS skills FROM employee e
        JOIN employee_service es ON (es.business_id,es.employee_id)=(e.business_id,e.id)
        JOIN service s ON (s.business_id,s.id)=(es.business_id,es.service_id) AND s.active
        WHERE e.business_id=:business AND e.active GROUP BY e.id ORDER BY e.id
    """, business=business_id)
    availability = []
    for worker in workers:
        windows = shift_windows(db, business_id, worker["id"], day)
        if windows and windows[-1][1] > now:
            busy = busy_ranges(db, business_id, worker["id"], now, local_time(day, 1440), now)
            availability.append((windows, sorted(busy), set(worker["skills"])))

    projected = {}
    for item in [*waiting, *candidates]:
        duration = timedelta(minutes=item["duration"])
        choices = []
        for index, (windows, busy, skills) in enumerate(availability):
            if item["service_id"] not in skills:
                continue
            start = next_gap(windows, busy, now, duration)
            if start is not None:
                choices.append((start, index))
        if not choices:
            projected[item["id"]] = None
            continue
        start, index = min(choices)
        projected[item["id"]] = max(0, math.ceil((start - now).total_seconds() / 60))
        if not item.get("candidate"):
            busy = availability[index][1]
            busy.append((start, start + duration))
            busy.sort()
    return projected


def employee_capacity(db, business_id, now):
    day = now.astimezone(BAKU).date()
    workers = rows(db, "SELECT id,name FROM employee WHERE business_id=:business AND active ORDER BY name,id",
                   business=business_id)
    for worker in workers:
        workspace = worker["id"]
        on_shift = any(start <= now < end for start, end in shift_windows(db, business_id, workspace, day))
        occupied = any(start <= now < end for start, end in
                       busy_ranges(db, business_id, workspace, now, local_time(day, 1440), now))
        worker["status"] = "busy" if occupied else ("available" if on_shift else "off_shift")
    return workers


def employee_is_serving(db, business_id, employee_id, now, ignore=None):
    return run(db, """
        SELECT EXISTS (
            SELECT 1 FROM reservation WHERE business_id=:business AND employee_id=:employee AND status='serving'
            UNION ALL
            SELECT 1 FROM queue_ticket WHERE business_id=:business AND employee_id=:employee
              AND (status='serving' OR (status='called' AND call_expires_at>:now))
              AND (CAST(:ignore AS uuid) IS NULL OR id<>:ignore)
        )
    """, business=business_id, employee=employee_id, now=now, ignore=ignore).scalar_one()


def appointment_due(db, business_id, employee_id, now):
    return first(db, """
        SELECT id FROM reservation WHERE business_id=:business AND employee_id=:employee
          AND status IN ('pending','confirmed') AND starts_at<=:now AND ends_at>:now
          AND EXISTS (SELECT 1 FROM employee_service es WHERE es.business_id=reservation.business_id
                      AND es.employee_id=reservation.employee_id AND es.service_id=reservation.service_id)
        ORDER BY starts_at LIMIT 1 FOR UPDATE
    """, business=business_id, employee=employee_id, now=now)


def minutes_before_next_reservation(db, business_id, employee_id, now, *, exclude_call=None):
    day = now.astimezone(BAKU).date()
    close = next((end for start, end in shift_windows(db, business_id, employee_id, day)
                  if start <= now < end), None)
    if close is None:
        raise HTTPException(409, "outside_working_hours")
    for start, end in busy_ranges(db, business_id, employee_id, now, close, now, exclude_call=exclude_call):
        if start <= now < end:
            raise HTTPException(409, "employee_busy")
        if now < start < close:
            close = start
    return math.floor((close - now).total_seconds() / 60)


def dispatch_next(db, business_id, employee_id, now, mode="start"):
    day = now.astimezone(BAKU).date()
    params = {"business": business_id, "employee": employee_id, "now": now, "day": day}
    run(db, """
        UPDATE queue_ticket SET status='expired',finished_at=:now WHERE business_id=:business
          AND employee_id=:employee AND status='called' AND call_expires_at<=:now
    """, **params)
    if employee_is_serving(db, business_id, employee_id, now):
        raise HTTPException(409, "employee_busy")
    due = appointment_due(db, business_id, employee_id, now)
    if due:
        if mode == "call":
            raise HTTPException(409, "appointment_priority")
        run(db, """
            UPDATE reservation SET status='serving',check_in_at=:now WHERE business_id=:business AND id=:id
        """, **params, id=due["id"])
        return {"kind": "appointment", "id": due["id"]}

    maximum = minutes_before_next_reservation(db, business_id, employee_id, now)
    if mode == "call":
        maximum -= CALL_MINUTES
    item = first(db, """
        SELECT id FROM queue_ticket WHERE business_id=:business AND day=:day
        AND status='waiting' AND duration<=:maximum
        AND EXISTS (SELECT 1 FROM employee_service es JOIN service s
                    ON (s.business_id,s.id)=(es.business_id,es.service_id)
                    WHERE es.business_id=queue_ticket.business_id AND s.active
                    AND es.employee_id=:employee AND es.service_id=queue_ticket.service_id)
        ORDER BY number LIMIT 1 FOR UPDATE SKIP LOCKED
    """, **params, maximum=maximum)
    if not item:
        raise HTTPException(409, "nothing_to_dispatch")
    run(db, """
        UPDATE queue_ticket SET status=:status,employee_id=:employee,started_at=:started,call_expires_at=:expires
        WHERE business_id=:business AND id=:id
    """, **params, id=item["id"], status="called" if mode == "call" else "serving",
        started=None if mode == "call" else now, expires=now + timedelta(minutes=CALL_MINUTES) if mode == "call" else None)
    result = {"kind": "ticket", "id": item["id"]}
    if mode == "call":
        result["status"] = "called"
    return result


def start_called(db, business_id, identifier, employee_id, now):
    item = required(first(db, """
        SELECT q.duration,q.status,q.call_expires_at,e.active AND s.active AND EXISTS
            (SELECT 1 FROM employee_service es WHERE (es.business_id,es.employee_id,es.service_id)=
                (q.business_id,q.employee_id,q.service_id)) AS eligible
        FROM queue_ticket q JOIN employee e ON (e.business_id,e.id)=(q.business_id,q.employee_id)
        JOIN service s ON (s.business_id,s.id)=(q.business_id,q.service_id)
        WHERE q.business_id=:business AND q.id=:id AND q.employee_id=:employee FOR UPDATE OF q
    """, business=business_id, id=identifier, employee=employee_id))
    if item["status"] != "called" or item["call_expires_at"] <= now:
        raise HTTPException(409, "call_expired")
    if not item["eligible"]:
        raise HTTPException(409, "specialist_not_qualified")
    if appointment_due(db, business_id, employee_id, now):
        raise HTTPException(409, "appointment_priority")
    if employee_is_serving(db, business_id, employee_id, now, ignore=identifier):
        raise HTTPException(409, "employee_busy")
    if item["duration"] > minutes_before_next_reservation(db, business_id, employee_id, now, exclude_call=identifier):
        raise HTTPException(409, "nothing_to_dispatch")
    run(db, """
        UPDATE queue_ticket SET status='serving',started_at=:now
        WHERE business_id=:business AND id=:id
    """, business=business_id, id=identifier, now=now)
