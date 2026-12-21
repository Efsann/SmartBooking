from fastapi import HTTPException

from .db import audit, first, required, run
from .scheduling import employee, lock_employees, require_qualification, validate_slot

OPEN_APPOINTMENTS = {"pending", "confirmed"}


def read_booking(db, business_id, identifier, lock=False):
    query = """
        SELECT id,employee_id,service_id,status,starts_at,ends_at FROM reservation
        WHERE business_id=:business AND id=:id AND kind='appointment'
    """
    return required(first(db, query + (" FOR UPDATE" if lock else ""),
                          business=business_id, id=identifier))


def can_manage(item, now):
    return item["status"] in OPEN_APPOINTMENTS and item["starts_at"] > now


def move_booking(db, business_id, identifier, form, actor, now):
    old = read_booking(db, business_id, identifier)
    lock_employees(db, business_id, old["employee_id"], form.employee_id)
    current = read_booking(db, business_id, identifier, lock=True)
    if (current != old or current["status"] not in OPEN_APPOINTMENTS
            or (actor is None and not can_manage(current, now))):
        raise HTTPException(409, "invalid_transition")
    employee(db, business_id, form.employee_id)
    require_qualification(db, business_id, form.employee_id, current["service_id"])
    finish = validate_slot(db, business_id, form.employee_id, form.starts_at,
                           current["ends_at"] - current["starts_at"], now, exclude=identifier)
    run(db, """
        UPDATE reservation SET employee_id=:employee,starts_at=:start,ends_at=:end
        WHERE business_id=:business AND id=:id
    """, employee=form.employee_id, start=form.starts_at, end=finish, business=business_id, id=identifier)
    audit(db, business_id, actor, "rescheduled", "appointment", identifier)
    return {"id": identifier, "starts_at": form.starts_at, "ends_at": finish}


def set_booking_status(db, business_id, identifier, actor, status, now):
    old = read_booking(db, business_id, identifier)
    lock_employees(db, business_id, old["employee_id"])
    current = read_booking(db, business_id, identifier, lock=True)
    transitions = {"pending": {"confirmed", "cancelled", "no_show"},
                   "confirmed": {"cancelled", "no_show"}, "serving": {"completed"}}
    if (current != old or status not in transitions.get(current["status"], set())
            or (status == "no_show" and current["starts_at"] > now)
            or (actor is None and (status != "cancelled" or not can_manage(current, now)))):
        raise HTTPException(409, "invalid_transition")
    run(db, """
        UPDATE reservation SET status=:status,finished_at=:finished WHERE business_id=:business AND id=:id
    """, status=status, finished=now if status == "completed" else None, business=business_id, id=identifier)
    audit(db, business_id, actor, status, "appointment", identifier)
    return {"id": identifier, "status": status}
