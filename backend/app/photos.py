from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from .auth import Owner
from .db import Business, DB, audit, first, required, run

router = APIRouter(tags=["employee photos"])
MAX_PHOTO = 200 * 1024


def image_type(content):
    if len(content) < 12:
        return None
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    return None


def store_photo(db, business_id, identifier, actor, payload, media):
    required(first(db, "SELECT id FROM employee WHERE business_id=:business AND id=:id",
                   business=business_id, id=identifier), "employee_not_found")
    run(db, """
        INSERT INTO employee_photo(business_id,employee_id,media_type,content)
        VALUES (:business,:id,:media,:content)
        ON CONFLICT (business_id,employee_id) DO UPDATE SET media_type=EXCLUDED.media_type,content=EXCLUDED.content
    """, business=business_id, id=identifier, media=media, content=payload)
    audit(db, business_id, actor, "updated", "employee", identifier)
    return {"has_photo": True}


@router.put("/admin/employees/{identifier}/photo")
async def upload_photo(identifier: UUID, request: Request, user: Owner, db: DB, shop: Business):
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_PHOTO:
            raise HTTPException(413, "photo_too_large")
        payload.extend(chunk)
    media = image_type(payload)
    if not media or request.headers.get("content-type") != media:
        raise HTTPException(422, "photo_invalid")
    return await run_in_threadpool(store_photo, db, shop["id"], identifier, user["id"], bytes(payload), media)


@router.delete("/admin/employees/{identifier}/photo")
def remove_photo(identifier: UUID, user: Owner, db: DB, shop: Business):
    run(db, "DELETE FROM employee_photo WHERE business_id=:business AND employee_id=:id",
        business=shop["id"], id=identifier)
    audit(db, shop["id"], user["id"], "updated", "employee", identifier)
    return {"has_photo": False}


@router.get("/employee-photos/{identifier}")
def public_photo(identifier: UUID, db: DB, shop: Business):
    photo = required(first(db, """
        SELECT p.media_type,p.content FROM employee_photo p JOIN employee e
          ON (e.business_id,e.id)=(p.business_id,p.employee_id)
        WHERE p.business_id=:business AND p.employee_id=:id AND e.active
    """, business=shop["id"], id=identifier))
    return Response(bytes(photo["content"]), media_type=photo["media_type"])
