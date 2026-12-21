import csv
import io
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query, Response

from .auth import Owner
from .db import Business, DB, audit, rows
from .operations import date_window

router = APIRouter(prefix="/admin", tags=["reporting"])


def report(db, business_id, start, end):
    interval = date_window(start, end)
    values = {"business": business_id, **interval}
    appointments = rows(db, """
        SELECT CAST(timezone('Asia/Baku',starts_at) AS date) AS day,status,
          count(*) AS count, coalesce(sum(price) FILTER (WHERE status IN ('pending','confirmed','serving')
            AND ends_at > now()),0) AS forecast
        FROM reservation WHERE business_id=:business AND kind='appointment'
        AND starts_at>=:start AND starts_at<:end GROUP BY 1,2
    """, **values)
    receipts = rows(db, """
        SELECT CAST(timezone('Asia/Baku',paid_at) AS date) AS day,sum(amount) AS total
        FROM payment WHERE business_id=:business AND paid_at>=:start AND paid_at<:end GROUP BY 1
    """, **values)
    days = {}
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        days[day] = {"day": day, "bookings": 0, "projected": 0, "actual": 0}
    totals = dict.fromkeys(["pending", "confirmed", "serving", "completed", "cancelled", "no_show"], 0)
    for item in appointments:
        day = days[item["day"]]
        day["bookings"] += item["count"]
        day["projected"] += item["forecast"]
        totals[item["status"]] += item["count"]
    for receipt in receipts:
        days[receipt["day"]]["actual"] = receipt["total"]
    return {"daily": list(days.values()), "statuses": totals,
            **{key: sum(day[key] for day in days.values()) for key in ("bookings", "projected", "actual")}}


@router.get("/analytics")
def analytics(start: date, end: date, user: Owner, db: DB, shop: Business):
    return report(db, shop["id"], start, end)


@router.get("/reports.csv")
def export(start: date, end: date, user: Owner, db: DB, shop: Business):
    data = report(db, shop["id"], start, end)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["date", "appointments", "projected_qapik", "actual_qapik"])
    writer.writerows((item["day"], item["bookings"], item["projected"], item["actual"]) for item in data["daily"])
    audit(db, shop["id"], user["id"], "exported", "report")
    return Response(output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="smartbooking-{start}-{end}.csv"'})


@router.get("/audit")
def audit_history(user: Owner, db: DB, shop: Business, offset: Annotated[int, Query(ge=0)] = 0):
    items = rows(db, """
        SELECT a.id,a.action,a.entity,a.entity_id,a.happened_at,u.email AS actor
        FROM audit_event a LEFT JOIN admin_user u ON (u.business_id,u.id)=(a.business_id,a.actor_id)
        WHERE a.business_id=:business ORDER BY a.happened_at DESC,a.id DESC LIMIT 51 OFFSET :offset
    """, business=shop["id"], offset=offset)
    return {"items": items[:50], "has_more": len(items) > 50}
