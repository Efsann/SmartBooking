from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException

from .config import BAKU
from .db import first, required, rows, run

OPEN = ("pending", "confirmed", "serving", "blocked")
SLOT_MINUTES = 15
BOOKING_DAYS = 60


def now_utc():
    return datetime.now(timezone.utc)


def local_time(day: date, minute=0):
    return datetime.combine(day, time.min, BAKU) + timedelta(minutes=minute)


def booking_day(day, now):
    today = now.astimezone(BAKU).date()
    if not today <= day <= today + timedelta(days=BOOKING_DAYS):
        raise HTTPException(422, "booking_window")


def lock_employees(db, business_id, *employees):
    for employee_id in sorted(set(employees)):
        required(first(db, """
            SELECT id FROM employee WHERE business_id=:business AND id=:id FOR NO KEY UPDATE
        """, business=business_id, id=employee_id), "employee_not_found")


def employee(db, business_id, employee_id):
    return required(first(db, """
        SELECT id,name FROM employee WHERE business_id=:business AND id=:id AND active
    """, business=business_id, id=employee_id), "employee_not_found")


def service(db, business_id, service_id, lock=False):
    query = """
        SELECT id,name_en,name_az,duration,price FROM service
        WHERE business_id=:business AND id=:id AND active
    """
    return required(first(db, query + (" FOR SHARE" if lock else ""),
                          business=business_id, id=service_id), "service_not_found")


def qualified(db, business_id, employee_id, service_id):
    return run(db, """
        SELECT EXISTS (SELECT 1 FROM employee_service WHERE business_id=:business
            AND employee_id=:employee AND service_id=:service)
    """, business=business_id, employee=employee_id, service=service_id).scalar_one()


def require_qualification(db, business_id, employee_id, service_id):
    if not qualified(db, business_id, employee_id, service_id):
        raise HTTPException(422, "specialist_not_qualified")


def shift_windows(db, business_id, employee_id, day):
    intervals = rows(db, """
        SELECT starts,ends FROM work_shift WHERE business_id=:business
          AND employee_id=:employee AND weekday=:weekday ORDER BY starts
    """, business=business_id, employee=employee_id, weekday=day.weekday())
    windows = []
    for interval in intervals:
        start = local_time(day, interval["starts"])
        end = local_time(day, interval["ends"])
        if windows and windows[-1][1] == start:
            windows[-1] = (windows[-1][0], end)
        else:
            windows.append((start, end))
    return windows


def overlaps(start, end, ranges):
    return any(start < busy_end and busy_start < end for busy_start, busy_end in ranges)


def busy_ranges(db, business_id, employee_id, start, end, now, exclude=None, exclude_call=None):
    result = rows(db, """
        SELECT starts_at,ends_at,status,check_in_at FROM reservation
        WHERE business_id=:business AND employee_id=:employee
          AND status IN ('pending','confirmed','serving','blocked')
          AND starts_at<:end AND (ends_at>:start OR status='serving')
          AND (CAST(:excluded AS uuid) IS NULL OR id<>:excluded)
    """, business=business_id, employee=employee_id, start=start, end=end, excluded=exclude)
    busy = []
    for item in result:
        finish = item["ends_at"]
        if item["status"] == "serving":
            finish = max(finish, item["check_in_at"] + (finish - item["starts_at"]), now + timedelta(minutes=5))
        busy.append((item["starts_at"], finish))
    walk_in = first(db, """
        SELECT started_at,duration,status,call_expires_at FROM queue_ticket
        WHERE business_id=:business AND employee_id=:employee
          AND (status='serving' OR (status='called' AND call_expires_at>:now))
          AND (CAST(:skip AS uuid) IS NULL OR id<>:skip)
    """, business=business_id, employee=employee_id, now=now, skip=exclude_call)
    if walk_in:
        if walk_in["status"] == "called":
            busy.append((now, walk_in["call_expires_at"] + timedelta(minutes=walk_in["duration"])))
        else:
            finish = max(walk_in["started_at"] + timedelta(minutes=walk_in["duration"]), now + timedelta(minutes=5))
            busy.append((walk_in["started_at"], finish))
    return busy


def available_slots(db, business_id, employee_id, service_id, day, now, *, duration=None, exclude=None):
    booking_day(day, now)
    employee(db, business_id, employee_id)
    if duration is None:
        offering = service(db, business_id, service_id)
        duration = timedelta(minutes=offering["duration"])
    if not qualified(db, business_id, employee_id, service_id):
        return []
    occupied = busy_ranges(db, business_id, employee_id, local_time(day), local_time(day, 1440), now, exclude)
    slots = []
    for start, end in shift_windows(db, business_id, employee_id, day):
        remainder = (start.hour * 60 + start.minute) % SLOT_MINUTES
        start += timedelta(minutes=(-remainder) % SLOT_MINUTES)
        while start + duration <= end:
            if start > now and not overlaps(start, start + duration, occupied):
                slots.append(start)
            start += timedelta(minutes=SLOT_MINUTES)
    return slots


def validate_slot(db, business_id, employee_id, start, duration, now, exclude=None):
    start = start.astimezone(BAKU)
    booking_day(start.date(), now)
    end = start + duration
    if (start <= now or start.minute % SLOT_MINUTES or start.second or start.microsecond
            or not any(left <= start and end <= right
                       for left, right in shift_windows(db, business_id, employee_id, start.date()))):
        raise HTTPException(422, "outside_working_hours")
    if overlaps(start, end, busy_ranges(db, business_id, employee_id, start, end, now, exclude)):
        raise HTTPException(409, "slot_taken")
    return end


def find_customer(db, business_id, contact):
    return run(db, """
        INSERT INTO customer (business_id,name,phone) VALUES (:business,:name,:phone)
        ON CONFLICT (business_id,phone) DO UPDATE SET phone=EXCLUDED.phone
        RETURNING id
    """, business=business_id, name=contact.name, phone=contact.phone).scalar_one()
