import hashlib
import ipaddress
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .config import settings
from sqlalchemy import create_engine

from .db import Business, DB, audit, first, run
from .schemas import Login

router = APIRouter(prefix="/auth", tags=["authentication"])
hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
dummy_hash = hasher.hash(secrets.token_urlsafe(32))
rate_engine = create_engine(settings().connection_url(), pool_pre_ping=True, pool_size=3,
                            max_overflow=2, pool_timeout=5, hide_parameters=True)


def token_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def new_token():
    return secrets.token_urlsafe(32)


def cookie_name():
    return "__Host-smartbooking" if settings().production else "smartbooking"


def active_token(request):
    token = request.cookies.get(cookie_name(), "")
    if re.fullmatch(r"[a-zA-Z0-9_-]{43}", token):
        return token_hash(token)
    return None


def rate_limit(request, scope, maximum, *, principal=None, seconds=60):
    if principal is None:
        raw_ip = request.headers.get("x-smartbooking-client-ip") if settings().production else None
        raw_ip = raw_ip or (request.client.host if request.client else "")
        try:
            principal = str(ipaddress.ip_address(raw_ip))
        except ValueError:
            principal = "unknown"
    now = int(time.time())
    bucket = now - now % seconds
    with rate_engine.begin() as db:
        hits = run(db, """
            INSERT INTO rate_bucket (scope,principal,bucket,hits) VALUES (:scope,:id,:bucket,1)
            ON CONFLICT (scope,principal,bucket) DO UPDATE SET hits=rate_bucket.hits+1
            RETURNING hits
        """, scope=scope, id=token_hash(principal), bucket=bucket).scalar_one()
    if hits > maximum:
        raise HTTPException(429, "rate_limited", headers={"Retry-After": str(bucket + seconds - now)})


def signed_in(request: Request, db: DB, shop: Business):
    digest = active_token(request)
    user = first(db, """
        SELECT u.id,u.email,u.role FROM admin_session s JOIN admin_user u
          ON (u.business_id,u.id)=(s.business_id,s.user_id)
        WHERE s.token_hash=:digest AND s.business_id=:business AND s.expires_at>now() AND u.active
    """, digest=digest, business=shop["id"]) if digest else None
    if not user:
        raise HTTPException(401, "sign_in_required")
    return user


Staff = Annotated[dict, Depends(signed_in, scope="function")]


def owner_only(user: Staff):
    if user["role"] != "owner":
        raise HTTPException(403, "owner_required")
    return user


Owner = Annotated[dict, Depends(owner_only, scope="function")]


@router.post("/login")
def login(form: Login, request: Request, response: Response, db: DB, shop: Business):
    email = form.email.casefold()
    rate_limit(request, "login_ip", 12)
    rate_limit(request, "login_account", 18, principal=f"{shop['id']}:{email}", seconds=900)
    user = first(db, """
        SELECT id,email,role,password_hash FROM admin_user
        WHERE business_id=:business AND email=:email AND active
    """, business=shop["id"], email=email)
    password = form.password.get_secret_value()
    try:
        is_valid = hasher.verify(user["password_hash"] if user else dummy_hash, password)
    except (VerificationError, InvalidHashError):
        is_valid = False
    # Serialize session creation with staff-account changes that revoke existing sessions.
    current = first(db, """
        SELECT id,email,role,password_hash FROM admin_user
        WHERE business_id=:business AND id=:id AND email=:email AND active AND password_hash=:digest
        FOR NO KEY UPDATE
    """, business=shop["id"], id=user["id"], email=email,
        digest=user["password_hash"]) if is_valid and user else None
    if current is None:
        audit(db, shop["id"], None, "login_failed", "session")
        db.commit()
        raise HTTPException(401, "invalid_credentials")
    user = current
    if hasher.check_needs_rehash(user["password_hash"]):
        run(db, "UPDATE admin_user SET password_hash=:password WHERE business_id=:business AND id=:id",
            password=hasher.hash(password), business=shop["id"], id=user["id"])
    previous = active_token(request)
    if previous:
        run(db, "DELETE FROM admin_session WHERE token_hash=:digest AND business_id=:business",
            digest=previous, business=shop["id"])
    secret = new_token()
    lifetime = timedelta(hours=settings().session_hours)
    run(db, """
        INSERT INTO admin_session (token_hash,business_id,user_id,expires_at)
        VALUES (:digest,:business,:user,:expiry)
    """, digest=token_hash(secret), business=shop["id"], user=user["id"],
        expiry=datetime.now(timezone.utc) + lifetime)
    audit(db, shop["id"], user["id"], "login", "session")
    response.set_cookie(cookie_name(), secret, max_age=int(lifetime.total_seconds()),
                        httponly=True, secure=settings().production, samesite="strict", path="/")
    return {key: user[key] for key in ("id", "email", "role")}


@router.get("/me")
def me(user: Staff):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: DB, shop: Business, user: Staff):
    run(db, "DELETE FROM admin_session WHERE token_hash=:digest AND business_id=:business",
        digest=active_token(request), business=shop["id"])
    audit(db, shop["id"], user["id"], "logout", "session")
    response.delete_cookie(cookie_name(), secure=settings().production, httponly=True, samesite="strict")
    return {"ok": True}
