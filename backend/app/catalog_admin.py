from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException

from .auth import Owner
from .config import BAKU
from .db import Business, DB, audit, first, required, rows, run
from .schemas import BlockIn, CategoryIn, EmployeeIn, ScheduleIn, ServiceIn
from .scheduling import lock_employees, now_utc, shift_windows

router = APIRouter(prefix="/admin", tags=["business settings"])
SERVICE_FIELDS = "id,name_en,name_az,duration,price,active,category_id,description_en,description_az"


def save_skills(db, business_id, employee_id, skill_ids):
    skills = sorted(set(skill_ids))
    params = {"business": business_id, "employee": employee_id, "skills": skills}
    if run(db, """
        SELECT count(*) FROM service WHERE business_id=:business AND id=ANY(CAST(:skills AS uuid[]))
    """, **params).scalar_one() != len(skills):
        raise HTTPException(422, "service_not_found")
    if run(db, """
        SELECT EXISTS (
            SELECT 1 FROM reservation WHERE business_id=:business AND employee_id=:employee
                AND (status='serving' OR (status IN ('confirmed','pending') AND ends_at>now()))
                AND NOT(service_id=ANY(CAST(:skills AS uuid[])))
            UNION ALL
            SELECT 1 FROM queue_ticket WHERE business_id=:business AND employee_id=:employee
                AND (status='serving' OR (status='called' AND call_expires_at>now()))
                AND NOT(service_id=ANY(CAST(:skills AS uuid[])))
        )
    """, **params).scalar_one():
        raise HTTPException(409, "qualification_has_work")
    run(db, """
        DELETE FROM employee_service WHERE business_id=:business AND employee_id=:employee
        AND NOT(service_id=ANY(CAST(:skills AS uuid[])))
    """, **params)
    run(db, """
        INSERT INTO employee_service(business_id,employee_id,service_id)
        SELECT :business,:employee,skill FROM unnest(CAST(:skills AS uuid[])) AS skill
        ON CONFLICT DO NOTHING
    """, **params)
    return skills


@router.get("/employees")
def employees(user: Owner, db: DB, shop: Business):
    return rows(db, """
        SELECT e.id,e.name,e.title,e.title_az,e.active,e.bio_en,e.bio_az,
          EXISTS (SELECT 1 FROM employee_photo p WHERE (p.business_id,p.employee_id)=(e.business_id,e.id)) AS has_photo,
          ARRAY(SELECT es.service_id FROM employee_service es
                WHERE (es.business_id,es.employee_id)=(e.business_id,e.id) ORDER BY es.service_id) AS service_ids
        FROM employee e WHERE e.business_id=:business ORDER BY e.name,e.id
    """, business=shop["id"])


@router.post("/employees", status_code=201)
def add_employee(form: EmployeeIn, user: Owner, db: DB, shop: Business):
    item = first(db, """
        INSERT INTO employee (business_id,name,title,title_az,active,bio_en,bio_az)
        VALUES (:business,:name,:title,:title_az,:active,:bio_en,:bio_az)
        RETURNING id,name,title,title_az,active,bio_en,bio_az
    """, business=shop["id"], **form.model_dump())
    item["service_ids"] = save_skills(db, shop["id"], item["id"], form.service_ids)
    audit(db, shop["id"], user["id"], "created", "employee", item["id"])
    return item


def update_employee(db, business_id, identifier, actor, item):
    lock_employees(db, business_id, identifier)
    values = {"business": business_id, "id": identifier}
    if not item["active"] and run(db, """
        SELECT EXISTS (
            SELECT 1 FROM reservation WHERE business_id=:business AND employee_id=:id
            AND (status='serving' OR (status IN ('confirmed','pending') AND ends_at>now()))
            UNION ALL SELECT 1 FROM queue_ticket WHERE business_id=:business AND employee_id=:id
              AND (status='serving' OR (status='called' AND call_expires_at>now()))
        )
    """, **values).scalar_one():
        raise HTTPException(409, "employee_has_work")
    updated = first(db, """
        UPDATE employee SET name=:name,title=:title,active=:active,title_az=COALESCE(:title_az,title_az),
            bio_en=COALESCE(:bio_en,bio_en),bio_az=COALESCE(:bio_az,bio_az)
        WHERE business_id=:business AND id=:id RETURNING id,name,title,title_az,active,bio_en,bio_az
    """, **values, name=item["name"], title=item["title"], active=item["active"],
        bio_en=item.get("bio_en"), bio_az=item.get("bio_az"), title_az=item.get("title_az"))
    if "service_ids" in item:
        updated["service_ids"] = save_skills(db, business_id, identifier, item["service_ids"])
    audit(db, business_id, actor, "updated" if item["active"] else "archived", "employee", identifier)
    return updated


@router.put("/employees/{identifier}")
def edit_employee(identifier: UUID, form: EmployeeIn, user: Owner, db: DB, shop: Business):
    values = {key: getattr(form, key) for key in ("name", "title", "active")}
    return update_employee(db, shop["id"], identifier, user["id"], {**values, **form.model_dump(exclude_unset=True)})


@router.delete("/employees/{identifier}")
def archive_employee(identifier: UUID, user: Owner, db: DB, shop: Business):
    current = required(first(db, """
        SELECT name,title FROM employee WHERE business_id=:business AND id=:id FOR NO KEY UPDATE
    """, business=shop["id"], id=identifier))
    return update_employee(db, shop["id"], identifier, user["id"], {**current, "active": False})


@router.get("/services")
def services(user: Owner, db: DB, shop: Business):
    return rows(db, f"""
        SELECT {SERVICE_FIELDS} FROM service WHERE business_id=:business ORDER BY name_en,id
    """, business=shop["id"])


@router.post("/services", status_code=201)
def add_service(form: ServiceIn, user: Owner, db: DB, shop: Business):
    check_category(db, shop["id"], form.category_id)
    item = first(db, f"""
        INSERT INTO service (business_id,name_en,name_az,duration,price,active,category_id,description_en,description_az)
        VALUES (:business,:name_en,:name_az,:duration,:price,:active,:category_id,:description_en,:description_az)
        RETURNING {SERVICE_FIELDS}
    """, business=shop["id"], **form.model_dump())
    audit(db, shop["id"], user["id"], "created", "service", item["id"])
    return item


@router.put("/services/{identifier}")
def edit_service(identifier: UUID, form: ServiceIn, user: Owner, db: DB, shop: Business):
    check_category(db, shop["id"], form.category_id)
    item = required(first(db, f"""
        UPDATE service SET name_en=:name_en,name_az=:name_az,duration=:duration,price=:price,active=:active,
          category_id=CASE WHEN :apply_category THEN CAST(:category_id AS uuid) ELSE category_id END,
          description_en=COALESCE(:description_en,description_en),description_az=COALESCE(:description_az,description_az)
        WHERE business_id=:business AND id=:id RETURNING {SERVICE_FIELDS}
    """, business=shop["id"], id=identifier, name_en=form.name_en, name_az=form.name_az,
        duration=form.duration, price=form.price, active=form.active, category_id=form.category_id,
        apply_category="category_id" in form.model_fields_set,
        description_en=form.model_dump(exclude_unset=True).get("description_en"),
        description_az=form.model_dump(exclude_unset=True).get("description_az")))
    audit(db, shop["id"], user["id"], "updated", "service", identifier)
    return item


@router.delete("/services/{identifier}")
def archive_service(identifier: UUID, user: Owner, db: DB, shop: Business):
    item = required(first(db, f"""
        UPDATE service SET active=false WHERE business_id=:business AND id=:id
        RETURNING {SERVICE_FIELDS}
    """, business=shop["id"], id=identifier))
    audit(db, shop["id"], user["id"], "archived", "service", identifier)
    return item


def check_category(db, business_id, category_id):
    if category_id is not None:
        required(first(db, "SELECT id FROM service_category WHERE business_id=:business AND id=:id",
                       business=business_id, id=category_id), "category_not_found")


@router.get("/categories")
def categories(user: Owner, db: DB, shop: Business):
    return rows(db, "SELECT id,name_en,name_az FROM service_category WHERE business_id=:business ORDER BY name_en,id",
                business=shop["id"])


@router.post("/categories", status_code=201)
def add_category(form: CategoryIn, user: Owner, db: DB, shop: Business):
    item = first(db, """
        INSERT INTO service_category(business_id,slug,name_en,name_az)
        VALUES (:business,cast(gen_random_uuid() AS text),:name_en,:name_az) RETURNING id,name_en,name_az
    """, business=shop["id"], **form.model_dump())
    audit(db, shop["id"], user["id"], "created", "category", item["id"])
    return item


@router.put("/categories/{identifier}")
def edit_category(identifier: UUID, form: CategoryIn, user: Owner, db: DB, shop: Business):
    item = required(first(db, """
        UPDATE service_category SET name_en=:name_en,name_az=:name_az WHERE business_id=:business AND id=:id
        RETURNING id,name_en,name_az
    """, business=shop["id"], id=identifier, **form.model_dump()))
    audit(db, shop["id"], user["id"], "updated", "category", identifier)
    return item


@router.delete("/categories/{identifier}")
def remove_category(identifier: UUID, user: Owner, db: DB, shop: Business):
    required(first(db, "DELETE FROM service_category WHERE business_id=:business AND id=:id RETURNING id",
                   business=shop["id"], id=identifier))
    audit(db, shop["id"], user["id"], "deleted", "category", identifier)
    return {"ok": True}


@router.get("/employees/{identifier}/schedule")
def get_schedule(identifier: UUID, user: Owner, db: DB, shop: Business):
    required(first(db, "SELECT id FROM employee WHERE business_id=:business AND id=:id",
                   business=shop["id"], id=identifier))
    return rows(db, """
        SELECT weekday,starts,ends FROM work_shift WHERE business_id=:business AND employee_id=:id
        ORDER BY weekday,starts
    """, business=shop["id"], id=identifier)


@router.put("/employees/{identifier}/schedule")
def set_schedule(identifier: UUID, form: ScheduleIn, user: Owner, db: DB, shop: Business):
    business_id = shop["id"]
    lock_employees(db, business_id, identifier)
    run(db, "DELETE FROM work_shift WHERE business_id=:business AND employee_id=:id",
        business=business_id, id=identifier)
    for shift in form.shifts:
        run(db, """
            INSERT INTO work_shift (business_id,employee_id,weekday,starts,ends)
            VALUES (:business,:id,:weekday,:starts,:ends)
        """, business=business_id, id=identifier, **shift.model_dump())
    upcoming = rows(db, """
        SELECT starts_at,ends_at FROM reservation WHERE business_id=:business AND employee_id=:id
        AND status IN ('confirmed','pending','serving') AND ends_at>now()
    """, business=business_id, id=identifier)
    for item in upcoming:
        day = item["starts_at"].astimezone(BAKU).date()
        if not any(left <= item["starts_at"] and item["ends_at"] <= right
                   for left, right in shift_windows(db, business_id, identifier, day)):
            raise HTTPException(409, "schedule_has_bookings")
    audit(db, business_id, user["id"], "updated", "schedule", identifier)
    return form.shifts


@router.get("/blocks")
def blocks(user: Owner, db: DB, shop: Business):
    return rows(db, """
        SELECT r.id,r.employee_id,e.name AS employee,r.starts_at,r.ends_at,r.reason
        FROM reservation r JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        WHERE r.business_id=:business AND r.kind='block' AND r.ends_at>now()
        ORDER BY r.starts_at LIMIT 500
    """, business=shop["id"])


@router.post("/blocks", status_code=201)
def add_block(form: BlockIn, user: Owner, db: DB, shop: Business):
    business_id = shop["id"]
    lock_employees(db, business_id, form.employee_id)
    if form.ends_at <= now_utc() or form.starts_at > now_utc() + timedelta(days=365):
        raise HTTPException(422, "invalid_block_time")
    item = first(db, """
        INSERT INTO reservation (business_id,employee_id,kind,status,starts_at,ends_at,reason)
        VALUES (:business,:employee_id,'block','blocked',:starts_at,:ends_at,:reason)
        RETURNING id,employee_id,starts_at,ends_at,reason
    """, business=business_id, **form.model_dump())
    audit(db, business_id, user["id"], "created", "block", item["id"])
    return item


@router.delete("/blocks/{identifier}")
def delete_block(identifier: UUID, user: Owner, db: DB, shop: Business):
    item = required(first(db, """
        SELECT employee_id FROM reservation WHERE business_id=:business AND id=:id AND kind='block'
    """, business=shop["id"], id=identifier))
    lock_employees(db, shop["id"], item["employee_id"])
    required(first(db, """
        DELETE FROM reservation WHERE business_id=:business AND id=:id AND kind='block' RETURNING id
    """, business=shop["id"], id=identifier))
    audit(db, shop["id"], user["id"], "deleted", "block", identifier)
    return {"ok": True}
