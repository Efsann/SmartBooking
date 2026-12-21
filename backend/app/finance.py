import csv
import io
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Response

from .auth import Owner
from .db import Business, DB, audit, first, required, rows
from .operations import date_window
from .schemas import ExpenseCategoryIn, ExpenseIn
from .workspace import Offset

router = APIRouter(prefix="/admin", tags=["finance"])
Period = Literal["day", "week", "month"]
PAYMENT_DETAILS = """
    SELECT p.amount,p.method,
           COALESCE(r.service_id,q.service_id) AS service_id,
           COALESCE(r.employee_id,q.employee_id) AS employee_id
    FROM payment p
    LEFT JOIN reservation r ON (r.business_id,r.id)=(p.business_id,p.reservation_id)
    LEFT JOIN queue_ticket q ON (q.business_id,q.id)=(p.business_id,p.ticket_id)
    WHERE p.business_id=:business AND p.paid_at>=:start AND p.paid_at<:end
"""


@router.get("/expense-categories")
def expense_categories(user: Owner, db: DB, shop: Business):
    return rows(db, "SELECT id,name FROM expense_category WHERE business_id=:business ORDER BY name,id",
                business=shop["id"])


@router.post("/expense-categories", status_code=201)
def add_expense_category(form: ExpenseCategoryIn, user: Owner, db: DB, shop: Business):
    item = first(db, """
        INSERT INTO expense_category(business_id,name) VALUES (:business,:name) RETURNING id,name
    """, business=shop["id"], name=form.name)
    audit(db, shop["id"], user["id"], "created", "expense_category", item["id"])
    return item


@router.put("/expense-categories/{identifier}")
def update_expense_category(identifier: UUID, form: ExpenseCategoryIn, user: Owner, db: DB, shop: Business):
    item = required(first(db, """
        UPDATE expense_category SET name=:name WHERE business_id=:business AND id=:id RETURNING id,name
    """, business=shop["id"], id=identifier, name=form.name))
    audit(db, shop["id"], user["id"], "updated", "expense_category", identifier)
    return item


@router.delete("/expense-categories/{identifier}")
def delete_expense_category(identifier: UUID, user: Owner, db: DB, shop: Business):
    required(first(db, "DELETE FROM expense_category WHERE business_id=:business AND id=:id RETURNING id",
                   business=shop["id"], id=identifier))
    audit(db, shop["id"], user["id"], "deleted", "expense_category", identifier)
    return {"ok": True}


@router.get("/expenses")
def expenses(start: date, end: date, user: Owner, db: DB, shop: Business,
             category_id: UUID | None = None, offset: Offset = 0):
    date_window(start, end, maximum=366)
    items = rows(db, """
        SELECT x.id,x.day,x.amount,x.description,x.category_id,c.name AS category
        FROM expense x JOIN expense_category c ON (c.business_id,c.id)=(x.business_id,x.category_id)
        WHERE x.business_id=:business AND x.day BETWEEN :start AND :end
          AND (CAST(:category AS uuid) IS NULL OR x.category_id=:category)
        ORDER BY x.day DESC,x.id LIMIT 51 OFFSET :offset
    """, business=shop["id"], start=start, end=end, category=category_id, offset=offset)
    return {"items": items[:50], "has_more": len(items) > 50}


def check_expense_category(db, business_id, category_id):
    required(first(db, "SELECT id FROM expense_category WHERE business_id=:business AND id=:id",
                   business=business_id, id=category_id), "category_not_found")


@router.post("/expenses", status_code=201)
def add_expense(form: ExpenseIn, user: Owner, db: DB, shop: Business):
    check_expense_category(db, shop["id"], form.category_id)
    item = first(db, """
        INSERT INTO expense(business_id,category_id,day,amount,description)
        VALUES (:business,:category_id,:day,:amount,:description) RETURNING id,category_id,day,amount,description
    """, business=shop["id"], **form.model_dump())
    audit(db, shop["id"], user["id"], "created", "expense", item["id"])
    return item


@router.put("/expenses/{identifier}")
def update_expense(identifier: UUID, form: ExpenseIn, user: Owner, db: DB, shop: Business):
    check_expense_category(db, shop["id"], form.category_id)
    item = required(first(db, """
        UPDATE expense SET category_id=:category_id,day=:day,amount=:amount,description=:description
        WHERE business_id=:business AND id=:id RETURNING id,category_id,day,amount,description
    """, business=shop["id"], id=identifier, **form.model_dump()))
    audit(db, shop["id"], user["id"], "updated", "expense", identifier)
    return item


@router.delete("/expenses/{identifier}")
def delete_expense(identifier: UUID, user: Owner, db: DB, shop: Business):
    required(first(db, "DELETE FROM expense WHERE business_id=:business AND id=:id RETURNING id",
                   business=shop["id"], id=identifier))
    audit(db, shop["id"], user["id"], "deleted", "expense", identifier)
    return {"ok": True}


def finance_report(db, business_id, start, end, period):
    bounds = {"from_day": start, "to_day": end, "business": business_id, "period": period,
              **date_window(start, end, maximum=366)}
    periods = rows(db, """
        WITH activity(day,actual,projected,expenses,bookings,cancelled) AS (
          SELECT CAST(timezone('Asia/Baku',paid_at) AS date),amount,0,0,0,0 FROM payment
            WHERE business_id=:business AND paid_at>=:start AND paid_at<:end
          UNION ALL
          SELECT CAST(timezone('Asia/Baku',starts_at) AS date),0,
            CASE WHEN status IN ('pending','confirmed','serving') AND ends_at>now() THEN price ELSE 0 END,
            0,1,CASE WHEN status='cancelled' THEN 1 ELSE 0 END FROM reservation
            WHERE business_id=:business AND kind='appointment' AND starts_at>=:start AND starts_at<:end
          UNION ALL
          SELECT day,0,0,amount,0,0 FROM expense WHERE business_id=:business AND day BETWEEN :from_day AND :to_day
        ), totals AS (
          SELECT CAST(date_trunc(CAST(:period AS text),CAST(day AS timestamp)) AS date) AS day,
            sum(actual) AS actual,sum(projected) AS projected,sum(expenses) AS expenses,
            sum(bookings) AS bookings,sum(cancelled) AS cancelled FROM activity GROUP BY 1
        ), buckets AS (
          SELECT DISTINCT CAST(date_trunc(CAST(:period AS text),stamp) AS date) AS day
          FROM generate_series(CAST(:from_day AS timestamp),CAST(:to_day AS timestamp),interval '1 day') AS stamp
        )
        SELECT b.day,COALESCE(t.actual,0) AS actual,COALESCE(t.projected,0) AS projected,
          COALESCE(t.expenses,0) AS expenses,COALESCE(t.actual,0)-COALESCE(t.expenses,0) AS net,
          COALESCE(t.bookings,0) AS bookings,COALESCE(t.cancelled,0) AS cancelled
        FROM buckets b LEFT JOIN totals t USING (day) ORDER BY day
    """, **bounds)
    by_service = rows(db, f"""
        WITH paid AS ({PAYMENT_DETAILS})
        SELECT s.id,s.name_en,s.name_az,sum(p.amount) AS amount,count(*) AS payments
        FROM paid p JOIN service s ON s.business_id=:business AND s.id=p.service_id
        GROUP BY s.id ORDER BY amount DESC,s.name_en
    """, **bounds)
    by_employee = rows(db, f"""
        WITH paid AS ({PAYMENT_DETAILS})
        SELECT e.id,e.name,sum(p.amount) AS amount,count(*) AS payments
        FROM paid p LEFT JOIN employee e ON e.business_id=:business AND e.id=p.employee_id
        GROUP BY e.id,e.name ORDER BY amount DESC,e.name
    """, **bounds)
    methods = rows(db, f"""
        WITH paid AS ({PAYMENT_DETAILS})
        SELECT method,sum(amount) AS amount,count(*) AS payments FROM paid GROUP BY method ORDER BY method
    """, **bounds)
    return {
        "periods": periods, "services": by_service, "employees": by_employee, "methods": methods,
        **{column: sum(item[column] for item in periods)
           for column in ("actual", "projected", "expenses", "net", "bookings", "cancelled")},
    }


@router.get("/finance")
def finance(start: date, end: date, user: Owner, db: DB, shop: Business, period: Period = "day"):
    return finance_report(db, shop["id"], start, end, period)


@router.get("/dashboard/insights")
def insights(start: date, end: date, user: Owner, db: DB, shop: Business, period: Period = "day"):
    business_id = shop["id"]
    values = {"business": business_id, **date_window(start, end, maximum=366)}
    totals = finance_report(db, business_id, start, end, period)
    statuses = rows(db, """
        SELECT status,count(*) AS total FROM reservation WHERE business_id=:business
          AND kind='appointment' AND starts_at>=:start AND starts_at<:end GROUP BY status ORDER BY status
    """, **values)
    popular = rows(db, """
        SELECT s.id,s.name_en,s.name_az,count(*) AS total FROM reservation r
        JOIN service s ON (s.business_id,s.id)=(r.business_id,r.service_id)
        WHERE r.business_id=:business AND r.starts_at>=:start AND r.starts_at<:end
          AND r.status NOT IN ('cancelled','no_show')
        GROUP BY s.id ORDER BY total DESC,s.name_en,s.id LIMIT 8
    """, **values)
    employees = rows(db, """
        SELECT e.id,e.name,count(*) FILTER(WHERE r.status='completed') AS completed,
            count(*) AS total FROM reservation r
        JOIN employee e ON (e.business_id,e.id)=(r.business_id,r.employee_id)
        WHERE r.business_id=:business AND r.kind='appointment' AND r.starts_at>=:start AND r.starts_at<:end
        GROUP BY e.id ORDER BY completed DESC,total DESC,e.name,e.id LIMIT 8
    """, **values)
    return {key: totals[key] for key in ("actual", "projected", "expenses", "net", "bookings", "periods")} | {
        "statuses": statuses, "popular": popular, "employees": employees,
    }

def spreadsheet_text(value):
    value = value or ""
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


@router.get("/finance.csv")
def finance_export(start: date, end: date, user: Owner, db: DB, shop: Business, period: Period = "day"):
    data = finance_report(db, shop["id"], start, end, period)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["period", "actual_qapik", "expected_qapik", "expense_qapik", "net_qapik", "reservations", "cancelled"])
    for item in data["periods"]:
        writer.writerow([item[key] for key in ("day", "actual", "projected", "expenses", "net", "bookings", "cancelled")])
    for section, label, secondary in (("services", "name_en", "name_az"), ("employees", "name", None), ("methods", "method", None)):
        writer.writerow([])
        writer.writerow([section, "label_az", "actual_qapik", "payments"])
        for item in data[section]:
            writer.writerow([spreadsheet_text(item[label]), spreadsheet_text(item.get(secondary)),
                             item["amount"], item["payments"]])
    audit(db, shop["id"], user["id"], "exported", "finance")
    return Response(output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="smartbooking-finance-{start}-{end}.csv"'})
