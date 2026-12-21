from datetime import timedelta

from .auth import new_token, token_hash
from .config import BAKU, settings
from .db import first, run
from .scheduling import local_time, now_utc


CATALOG = (
    ("hair", "Haircuts & Styling", "Saç kəsimi və üslub", (
        ("Precision haircut", "Dəqiq saç kəsimi", "Consultation, custom cut and a light finish.", "Məsləhət, fərdi kəsim və yüngül forma.", 45, 3500),
        ("Signature blowout", "İmza fen düzümü", "A wash and volumizing brush finish.", "Saçın yuyulması və həcmli fen düzümü.", 45, 3000),
        ("Curly hair shaping", "Buruq saç forması", "Dry shaping and curl styling guidance.", "Quru kəsim və buruqların formalaşdırılması üzrə məsləhət.", 60, 4500),
        ("Event updo", "Tədbir üçün saç düzümü", "Pinned or braided styling for special occasions.", "Xüsusi günlər üçün yığılmış və ya hörülmüş saç düzümü.", 75, 5500),
    )),
    ("barber", "Barbering", "Bərbər xidmətləri", (
        ("Skin fade", "Sıfıra keçid", "Gradual clipper fade, line-up and finish.", "Tədrici maşın kəsimi, kontur və forma.", 45, 3200),
        ("Hot towel shave", "İsti dəsmalla təraş", "Classic straight razor shave with a hot towel.", "İsti dəsmal ilə klassik ülgüc təraşı.", 30, 2800),
        ("Beard shaping", "Saqqal forması", "Detailed trim and tailored beard outline.", "Fərdi saqqal konturu və dəqiq düzəliş.", 30, 2300),
        ("Cut and beard", "Saç və saqqal kəsimi", "A barber cut with beard shaping in one visit.", "Bir ziyarətdə saç kəsimi və saqqal forması.", 60, 4500),
    )),
    ("color", "Color & Treatments", "Rəngləmə və qulluq", (
        ("Root touch-up", "Saç dibinin rənglənməsi", "Match and refresh regrowth with one base shade.", "Saç dibinin uyğun əsas tonla yenilənməsi.", 75, 6500),
        ("Gloss & tone", "Parıltı və tonlama", "A color refresh with a polished finish.", "Rəngin və saç parıltısının yenilənməsi.", 45, 4800),
        ("Partial highlights", "Qismən melir", "Foil placement around the parting and face.", "Ayrım və üz ətrafında folqa ilə melir.", 105, 9500),
        ("Repair ritual", "Bərpa qulluğu", "A conditioning treatment and blow dry.", "Bərpa maskası və fenlə qurutma.", 60, 5200),
    )),
    ("beauty", "Nails & Beauty", "Dırnaq və gözəllik", (
        ("Classic manicure", "Klassik manikür", "Nail shaping, cuticle care and polish.", "Dırnaq forması, kutikula qulluğu və lak.", 45, 2700),
        ("Gel manicure", "Gel manikür", "Nail preparation and a durable gel finish.", "Dırnaqların hazırlanması və qalıcı gel örtüyü.", 60, 4200),
        ("Brow shaping", "Qaş forması", "A measured brow shape with gentle cleanup.", "Qaşların ölçülüb formalaşdırılması və təmizlənməsi.", 20, 1600),
        ("Brow tint & shape", "Qaş rəngləmə və forma", "Brow styling with a custom tint.", "Fərdi tonla qaş rəngləmə və forma.", 35, 2600),
    )),
)

WORKERS = (
    ("Nigar Rahimli", "Hair stylist", "Specializes in textured and curly cuts.", "Buruq və teksturalı saç kəsimində ixtisaslaşır.", ("hair",), (0, 1, 2, 4, 5), 540, 1080),
    ("Orkhan Karimli", "Barber", "Classic shaves and precision fades.", "Klassik təraş və dəqiq keçidli kəsimlər.", ("barber",), (0, 2, 3, 4, 6), 600, 1140),
    ("Sevda Abbasli", "Colorist", "Soft highlights and maintenance color.", "Yumşaq melir və rəng yeniləməsi.", ("color", "hair"), (1, 2, 3, 5, 6), 630, 1170),
    ("Fidan Safarli", "Nail technician", "Manicures and detailed nail preparation.", "Manikür və dırnaqların detallı hazırlanması.", ("beauty",), (0, 1, 3, 4, 5), 600, 1020),
    ("Javid Huseynli", "Barber and stylist", "Short cuts and bespoke beard shapes.", "Qısa saç kəsimi və fərdi saqqal formaları.", ("barber", "hair"), (1, 3, 4, 5, 6), 660, 1200),
    ("Narmin Valiyeva", "Beauty specialist", "Brow styling and occasion-ready finishes.", "Qaş forması və tədbirə uyğun görünüş.", ("beauty", "hair"), (0, 2, 4, 5, 6), 570, 1110),
)


def insert_services(db, business):
    by_category = {}
    for slug, en, az, services in CATALOG:
        category = first(db, """
            INSERT INTO service_category(business_id,slug,name_en,name_az) VALUES (:business,:slug,:en,:az)
            ON CONFLICT DO NOTHING RETURNING id
        """, business=business, slug=slug, en=en, az=az)
        if not category:
            category = first(db, """
                SELECT id FROM service_category WHERE business_id=:business AND (slug=:slug OR lower(name_en)=lower(:en))
                ORDER BY (slug=:slug) DESC,id LIMIT 1
            """, business=business, slug=slug, en=en)
        by_category[slug] = []
        for english, azeri, description_en, description_az, duration, price in services:
            item = first(db, """
                SELECT id,price,duration,active,name_en FROM service WHERE business_id=:business AND lower(name_en)=lower(:en)
                ORDER BY id LIMIT 1
            """, business=business, en=english)
            if not item:
                item = first(db, """
                    INSERT INTO service(business_id,category_id,name_en,name_az,description_en,description_az,duration,price)
                    VALUES (:business,:category,:en,:az,:description_en,:description_az,:duration,:price)
                    RETURNING id,price,duration,active,name_en
                """, business=business, category=category["id"], en=english, az=azeri,
                    description_en=description_en, description_az=description_az, duration=duration, price=price)
            if item["active"]:
                by_category[slug].append(item)
    return by_category


def insert_workers(db, business, services):
    employees = []
    for name, title, bio_en, bio_az, categories, days, starts, ends in WORKERS:
        if first(db, "SELECT id FROM employee WHERE business_id=:business AND lower(name)=lower(:name)",
                 business=business, name=name):
            continue
        worker = run(db, """
            INSERT INTO employee(business_id,name,title,bio_en,bio_az)
            VALUES (:business,:name,:title,:bio_en,:bio_az) RETURNING id
        """, business=business, name=name, title=title, bio_en=bio_en, bio_az=bio_az).scalar_one()
        offers = [item for category in categories for item in services[category]
                  if category != "beauty"
                  or item["name_en"] in ({"Classic manicure", "Gel manicure"} if title == "Nail technician"
                                         else {"Brow shaping", "Brow tint & shape"})]
        for item in offers:
            run(db, """
                INSERT INTO employee_service(business_id,employee_id,service_id) VALUES (:business,:worker,:service)
            """, business=business, worker=worker, service=item["id"])
        for day in days:
            # The split shift demonstrates that lunch is unavailable for booking and dispatch.
            for left, right in ((starts, 780), (840, ends)):
                run(db, """
                    INSERT INTO work_shift(business_id,employee_id,weekday,starts,ends)
                    VALUES (:business,:worker,:day,:left,:right)
                """, business=business, worker=worker, day=day, left=left, right=right)
        employees.append((worker, offers, days, starts))
    return employees


def insert_visits(db, business, employees, today):
    for index, (employee, offers, days, opening) in enumerate(employees, start=1):
        if not offers:
            continue
        customer = first(db, """
            INSERT INTO customer(business_id,name,phone,notes) VALUES (:business,:name,:phone,'Development example')
            ON CONFLICT DO NOTHING RETURNING id
        """, business=business, name=f"Demo Guest {index}", phone=f"+994000910{index:03}")
        if not customer:
            continue
        past = today - timedelta(days=index)
        future = today + timedelta(days=index)
        while past.weekday() not in days:
            past -= timedelta(days=1)
        while future.weekday() not in days:
            future += timedelta(days=1)
        service = next((item for item in offers if item["duration"] <= 120), None)
        if service is None:
            continue
        for visit_day, status in ((past, "completed"), (future, "confirmed")):
            start = local_time(visit_day, max(840, opening))
            end = start + timedelta(minutes=service["duration"])
            identifier = run(db, """
                INSERT INTO reservation(business_id,employee_id,service_id,customer_id,kind,status,
                    starts_at,ends_at,price,tracking_hash,check_in_at,finished_at,created_at)
                VALUES (:business,:employee,:service,:customer,'appointment',:status,:start,:end,:price,
                    :hash,:checked_in,:finished,:created) RETURNING id
            """, business=business, employee=employee, service=service["id"], customer=customer["id"],
                status=status, start=start, end=end, price=service["price"], hash=token_hash(new_token()),
                checked_in=start if status == "completed" else None,
                finished=end if status == "completed" else None, created=start - timedelta(days=1)).scalar_one()
            if status == "completed":
                run(db, """
                    INSERT INTO payment(business_id,reservation_id,amount,method,recorded_by,paid_at)
                    SELECT :business,:reservation,:amount,:method,id,:paid FROM admin_user
                    WHERE business_id=:business AND role='owner' ORDER BY id LIMIT 1
                """, business=business, reservation=identifier, amount=service["price"],
                    method="card" if index % 2 else "cash", paid=end)
        if index <= 3:
            day = today if index == 1 else past
            number = run(db, """
                INSERT INTO queue_counter(business_id,day,last_number) VALUES (:business,:day,1)
                ON CONFLICT (business_id,day) DO UPDATE SET last_number=queue_counter.last_number+1
                RETURNING last_number
            """, business=business, day=day).scalar_one()
            start = local_time(day, 900)
            run(db, """
                INSERT INTO queue_ticket(business_id,customer_id,service_id,day,number,status,duration,price,
                   tracking_hash,employee_id,created_at,started_at,finished_at)
                VALUES (:business,:customer,:service,:day,:number,:status,:duration,:price,:hash,
                   :employee,:created,:started,:finished)
            """, business=business, customer=customer["id"], service=service["id"], day=day, number=number,
                status="waiting" if day == today else "completed", duration=service["duration"], price=service["price"],
                hash=token_hash(new_token()), employee=None if day == today else employee,
                created=now_utc() if day == today else start,
                started=None if day == today else start, finished=None if day == today else start + timedelta(minutes=service["duration"]))


def seed_product_demo(db):
    if settings().production:
        raise ValueError("The product demo is available only in development or test")
    business = first(db, "SELECT id,demo FROM business WHERE slug=:slug AND active", slug=settings().business_slug)
    if not business or not business["demo"]:
        raise ValueError("Initialize or select a development demo business first")
    identifier = business["id"]
    if not first(db, """
        INSERT INTO demo_seed_version(business_id,version) VALUES (:business,'1.1')
        ON CONFLICT DO NOTHING RETURNING version
    """, business=identifier):
        return False
    today = now_utc().astimezone(BAKU).date()
    catalog = insert_services(db, identifier)
    workers = insert_workers(db, identifier, catalog)
    insert_visits(db, identifier, workers, today)
    for index, (name, note, amount) in enumerate((
        ("Supplies", "Demo styling supplies", 8700),
        ("Utilities", "Demo studio utilities", 12500),
        ("Equipment", "Demo chair maintenance", 4500),
    )):
        category = run(db, """
            INSERT INTO expense_category(business_id,name) VALUES (:business,:name)
            ON CONFLICT (business_id,name) DO UPDATE SET name=EXCLUDED.name RETURNING id
        """, business=identifier, name=name).scalar_one()
        run(db, """
            INSERT INTO expense(business_id,category_id,day,amount,description)
            VALUES (:business,:category,:day,:amount,:note)
        """, business=identifier, category=category, day=today - timedelta(days=index + 1), amount=amount, note=note)
    run(db, """
        UPDATE business SET
          description_en=COALESCE(NULLIF(description_en,''),'A fictional Baku studio for hair, barbering, and beauty services.'),
          description_az=COALESCE(NULLIF(description_az,''),'Saç, bərbər və gözəllik xidmətləri üçün Bakıda nümunə studiya.'),
          address=COALESCE(NULLIF(address,''),'Sample studio address, Baku'),
          phone=COALESCE(NULLIF(phone,''),'+994000000000'),
          opening_hours=CASE WHEN opening_hours='[]' THEN
              (SELECT jsonb_agg(jsonb_build_object('weekday',day,'starts',540,'ends',1200) ORDER BY day)
                  FROM generate_series(0,6) AS day) ELSE opening_hours END
        WHERE id=:business
    """, business=identifier)
    return True
