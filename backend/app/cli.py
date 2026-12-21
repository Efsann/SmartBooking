import argparse
import getpass
import os
import re
from pathlib import Path

from .auth import hasher
from .config import settings
from .db import engine, first, run


def create_user(db, business, email, role, password, *, replace=False):
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
        raise ValueError("Enter a valid email")
    if not 12 <= len(password) <= 256:
        raise ValueError("Use a password of 12 to 256 characters")
    params = {"business": business, "email": email.lower(), "role": role, "password": hasher.hash(password)}
    if replace:
        user = first(db, """
            UPDATE admin_user SET password_hash=:password
            WHERE business_id=:business AND email=:email RETURNING id
        """, **params)
        if not user:
            raise ValueError("User does not exist")
        run(db, "DELETE FROM admin_session WHERE business_id=:business AND user_id=:id",
            business=business, id=user["id"])
        return
    run(db, """
        INSERT INTO admin_user (business_id,email,role,password_hash)
        VALUES (:business,:email,:role,:password)
    """, **params)


def create_business(db, name, demo=False):
    slug = settings().business_slug
    return run(db, """
        INSERT INTO business (slug,name,demo) VALUES (:slug,:name,:demo)
        ON CONFLICT (slug) DO UPDATE SET slug=EXCLUDED.slug RETURNING id,demo
    """, slug=slug, name=name, demo=demo).mappings().one()


def seed_demo(db, email, password):
    if settings().production:
        raise ValueError("Demo seeding requires a development or test environment")
    shop = create_business(db, "Studio Demo", True)
    if not shop["demo"]:
        raise ValueError("The configured tenant already belongs to a real business")
    business = shop["id"]
    if not first(db, "SELECT id FROM admin_user WHERE business_id=:business AND email=:email",
                 business=business, email=email.lower()):
        create_user(db, business, email, "owner", password)
    if first(db, "SELECT id FROM employee WHERE business_id=:business LIMIT 1", business=business):
        return
    for name, title in (("Aylin Mammadova", "Stylist"), ("Murad Aliyev", "Barber"), ("Leyla Hasanli", "Stylist")):
        worker = run(db, """
            INSERT INTO employee (business_id,name,title) VALUES (:business,:name,:title) RETURNING id
        """, business=business, name=name, title=title).scalar_one()
        run(db, """
            INSERT INTO work_shift (business_id,employee_id,weekday,starts,ends)
            SELECT :business,:worker,day,540,1200 FROM generate_series(0,6) AS day
        """, business=business, worker=worker)
    for en, az, duration, price in (("Classic haircut", "Klassik saç kəsimi", 30, 2500),
                                    ("Beard trim", "Saqqal düzəltmə", 15, 1500),
                                    ("Wash & style", "Saç yuma və fen", 45, 3500)):
        run(db, """
            INSERT INTO service (business_id,name_en,name_az,duration,price)
            VALUES (:business,:en,:az,:duration,:price)
        """, business=business, en=en, az=az, duration=duration, price=price)
    run(db, """
        INSERT INTO employee_service (business_id,employee_id,service_id)
        SELECT e.business_id,e.id,s.id FROM employee e JOIN service s USING (business_id)
        WHERE e.business_id=:business ON CONFLICT DO NOTHING
    """, business=business)


def main():
    parser = argparse.ArgumentParser(description="SmartBooking operator CLI")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("--name", required=True)
    init.add_argument("--email", required=True)
    user = commands.add_parser("user")
    user.add_argument("--email", required=True)
    user.add_argument("--role", choices=("owner", "staff"), default="staff")
    user.add_argument("--reset", action="store_true")
    demo = commands.add_parser("demo")
    demo.add_argument("--email", default="owner@example.test")
    commands.add_parser("demo-v11")
    commands.add_parser("demo-v12")
    commands.add_parser("cleanup")
    commands.add_parser("grant-runtime")
    args = parser.parse_args()
    with engine.begin() as db:
        if args.command == "demo-v12":
            from .demo_release import curate_demo
            print("Demo catalog curated." if curate_demo(db) else "Demo catalog already curated.")
            return
        if args.command == "demo-v11":
            from .demo_upgrade import seed_product_demo
            print("Demo examples added." if seed_product_demo(db) else "Demo examples already initialized.")
            return
        if args.command == "grant-runtime":
            db.exec_driver_sql(Path("runtime-grants.sql").read_text(encoding="utf-8"))
            return
        if args.command == "cleanup":
            run(db, "DELETE FROM admin_session WHERE expires_at<now()")
            run(db, "DELETE FROM rate_bucket WHERE bucket < extract(epoch FROM now()) - 86400")
            run(db, """
                WITH expired AS (
                    UPDATE queue_ticket SET status='expired',finished_at=now()
                    WHERE (status='waiting' AND day<CAST(timezone('Asia/Baku',now()) AS date))
                        OR (status='called' AND call_expires_at<=now())
                    RETURNING business_id,id
                )
                INSERT INTO audit_event(business_id,action,entity,entity_id)
                SELECT business_id,'expired','ticket',CAST(id AS text) FROM expired
            """)
            run(db, """
                WITH missed AS (
                    UPDATE reservation SET status='no_show'
                    WHERE status IN ('pending','confirmed') AND ends_at<now()-interval '30 minutes'
                    RETURNING business_id,id
                )
                INSERT INTO audit_event(business_id,action,entity,entity_id)
                SELECT business_id,'no_show','appointment',CAST(id AS text) FROM missed
            """)
            return
        password = os.environ.get("SMARTBOOKING_DEMO_PASSWORD") if args.command == "demo" else None
        if password is None:
            password = getpass.getpass("Password (at least 12 characters): ")
            if password != getpass.getpass("Repeat password: "):
                parser.error("Passwords do not match")
        if args.command == "demo":
            seed_demo(db, args.email, password)
        elif args.command == "init":
            shop = create_business(db, args.name)
            if shop["demo"]:
                parser.error("Choose a fresh business slug for production")
            create_user(db, shop["id"], args.email, "owner", password)
        else:
            shop = first(db, "SELECT id FROM business WHERE slug=:slug", slug=settings().business_slug)
            if not shop:
                parser.error("Initialize the business first")
            create_user(db, shop["id"], args.email, args.role, password, replace=args.reset)


if __name__ == "__main__":
    main()
