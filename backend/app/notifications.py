import json
import logging
from urllib.request import Request, urlopen

from .config import settings
from .db import engine, first, run


def enqueue_notification(db, tasks, business_id, kind, message):
    preferences = first(db, """
        SELECT notify_bookings,notify_queue FROM business WHERE id=:business
    """, business=business_id)
    enabled = preferences["notify_bookings" if kind == "appointment" else "notify_queue"]
    will_send = enabled and bool(settings().telegram_bot_token) and not settings().environment == "test"
    event_id = run(db, """
        INSERT INTO notification_event(business_id,kind,status) VALUES (:business,:kind,:status) RETURNING id
    """, business=business_id, kind=kind, status="queued" if will_send else "disabled").scalar_one()
    if will_send:
        tasks.add_task(telegram, business_id, event_id, message)


def telegram(business_id, event_id, message):
    config = settings()
    if not config.telegram_bot_token:
        return
    token = config.telegram_bot_token.get_secret_value()
    payload = json.dumps({"chat_id": config.telegram_chat_id, "text": message}).encode()
    request = Request(f"https://api.telegram.org/bot{token}/sendMessage",
                      data=payload, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=3) as response:
            status = "delivered" if json.loads(response.read(4096)).get("ok") else "failed"
    except (OSError, ValueError):
        status = "failed"
        logging.getLogger("smartbooking").warning('{"event":"telegram_delivery_failed"}')
    with engine.begin() as db:
        run(db, "UPDATE notification_event SET status=:status WHERE business_id=:business AND id=:id",
            status=status, business=business_id, id=event_id)
