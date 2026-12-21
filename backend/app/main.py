import json
import logging
import re
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError, TimeoutError
from starlette.concurrency import run_in_threadpool

from . import auth, catalog_admin, finance, operations, photos, public, reports, workspace
from .config import REVISION, settings
from .db import active_business, engine, first

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("smartbooking")
config = settings()
app = FastAPI(title="SmartBooking", version="1.2.0",
              docs_url=None if config.production else "/api/docs",
              openapi_url=None if config.production else "/api/openapi.json", redoc_url=None)
api = APIRouter(prefix="/api")
LIMITS = {
    ("POST", "/api/bookings"): ("bookings", 12),
    ("POST", "/api/queue"): ("queue_join", 12),
    ("POST", "/api/track"): ("track", 45),
    ("POST", "/api/track/availability"): ("track_availability", 30),
    ("POST", "/api/track/reschedule"): ("track_write", 12),
    ("POST", "/api/track/cancel"): ("track_write", 12),
    ("GET", "/api/availability"): ("availability", 90),
    ("GET", "/api/queue"): ("queue_read", 90),
    ("GET", "/api/queue/board"): ("queue_board", 90),
}
CONFLICTS = {
    "reservation_overlap": "slot_taken",
    "shift_overlap": "shift_overlap",
    "customer_phone": "phone_in_use",
    "queue_one_waiting_per_customer": "already_in_queue",
    "queue_serving": "employee_busy",
    "reservation_serving": "employee_busy",
    "service_category_name": "category_exists",
    "admin_user_business_id_email_key": "account_exists",
    "expense_business_id_category_id_fkey": "expense_category_in_use",
}


@app.middleware("http")
async def protect_and_log(request: Request, call_next):
    started = perf_counter()
    request_id = str(uuid4())
    try:
        path = request.url.path
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.headers.get("origin") != config.app_origin:
            response = JSONResponse({"detail": "invalid_origin"}, status_code=403)
        elif int(request.headers.get("content-length", "0")) > (
            photos.MAX_PHOTO if request.method == "PUT" and
            re.fullmatch(r"/api/admin/employees/[a-fA-F0-9-]{36}/photo", path) else 16384
        ):
            response = JSONResponse({"detail": "request_too_large"}, status_code=413)
        else:
            policy = LIMITS.get((request.method, path.rstrip("/")))
            if policy:
                await run_in_threadpool(auth.rate_limit, request, *policy)
            response = await call_next(request)
    except HTTPException as error:
        response = JSONResponse({"detail": error.detail}, status_code=error.status_code, headers=error.headers)
    except (OperationalError, TimeoutError):
        response = JSONResponse({"detail": "database_unavailable"}, status_code=503)
    except Exception as error:
        log.error(json.dumps({"event": "request_error", "id": request_id, "type": type(error).__name__}))
        response = JSONResponse({"detail": "server_error"}, status_code=500)
    response.headers["X-Request-ID"] = request_id
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    log.info(json.dumps({"event": "request", "id": request_id, "method": request.method,
                         "route": getattr(request.scope.get("route"), "path", None),
                         "status": response.status_code, "ms": round((perf_counter() - started) * 1000)}))
    return response


@app.exception_handler(RequestValidationError)
def safe_validation(_, error):
    return JSONResponse({
        "detail": "invalid_input",
        "fields": [{"location": list(item["loc"]), "type": item["type"]} for item in error.errors()],
    }, status_code=422)


@app.exception_handler(IntegrityError)
def integrity_failure(_, error):
    diagnostic = getattr(error.orig, "diag", None)
    code = CONFLICTS.get(getattr(diagnostic, "constraint_name", None), "data_conflict")
    return JSONResponse({"detail": code}, status_code=409)


@api.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


@api.get("/ready", tags=["health"])
def ready():
    try:
        with engine.connect() as db:
            revision = first(db, "SELECT version_num FROM alembic_version")
            tenant = active_business(db, config)
            if revision and revision["version_num"] == REVISION and tenant:
                return {"status": "ready"}
    except (OperationalError, ProgrammingError, TimeoutError):
        pass
    return JSONResponse({"status": "unavailable"}, status_code=503)


for router in (auth.router, public.router, catalog_admin.router, operations.router, reports.router, photos.router,
               workspace.router, finance.router):
    api.include_router(router)
app.include_router(api)
