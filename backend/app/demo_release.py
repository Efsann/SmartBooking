from .config import settings
from .db import first, run
from .demo_upgrade import CATALOG, WORKERS


LEGACY_SERVICES = (
    ("Classic haircut", "Klassik saç kəsimi", "hair", 30, 2500,
     "A consultation, classic cut and neat finish.", "Məsləhət, klassik saç kəsimi və səliqəli forma."),
    ("Beard trim", "Saqqal düzəltmə", "barber", 15, 1500,
     "A quick beard trim and contour tidy-up.", "Saqqalın qısaldılması və konturların düzəldilməsi."),
    ("Wash & style", "Saç yuma və fen", "hair", 45, 3500,
     "A wash and brush finish suited to your hair.", "Saçın yuyulması və fenlə saç tipinə uyğun formalaşdırılması."),
)


def curate_demo(db):
    config = settings()
    if config.production:
        raise ValueError("Demo curation is limited to development and test")
    shop = first(db, """
        SELECT b.id FROM business b JOIN demo_seed_version d ON d.business_id=b.id
        WHERE b.slug=:slug AND b.active AND b.demo AND d.version='1.1'
    """, slug=config.business_slug)
    if not shop:
        raise ValueError("Initialize the v1.1 development demo before curating it")
    business = shop["id"]
    legacy = first(db, """
        INSERT INTO demo_seed_version(business_id,version) VALUES (:business,'1.2')
        ON CONFLICT DO NOTHING RETURNING version
    """, business=business)
    beauty = first(db, """
        INSERT INTO demo_seed_version(business_id,version) VALUES (:business,'1.2-beauty')
        ON CONFLICT DO NOTHING RETURNING version
    """, business=business)
    if not (legacy or beauty):
        return False
    run(db, "SELECT id FROM employee WHERE business_id=:business ORDER BY id FOR UPDATE", business=business)
    if legacy:
        curate_legacy_catalog(db, business)
    if beauty:
        curate_beauty_assignments(db, business)
    return True


def curate_legacy_catalog(db, business):
    for en, az, slug, duration, price, description_en, description_az in LEGACY_SERVICES:
        run(db, """
            UPDATE service s SET category_id=COALESCE(s.category_id,c.id),
              description_en=COALESCE(NULLIF(s.description_en,''),:description_en),
              description_az=COALESCE(NULLIF(s.description_az,''),:description_az)
            FROM service_category c
            WHERE s.business_id=:business AND c.business_id=s.business_id AND c.slug=:slug
              AND s.name_en=:en AND s.name_az=:az AND s.duration=:duration AND s.price=:price
        """, business=business, slug=slug, en=en, az=az, duration=duration, price=price,
            description_en=description_en, description_az=description_az)

    for name, title, en, az, duration, price in (
        ("Aylin Mammadova", "Stylist", "Beard trim", "Saqqal düzəltmə", 15, 1500),
        ("Leyla Hasanli", "Stylist", "Beard trim", "Saqqal düzəltmə", 15, 1500),
        ("Murad Aliyev", "Barber", "Wash & style", "Saç yuma və fen", 45, 3500),
    ):
        remove_unbooked_assignment(db, business, (name, title, "", ""), (en, az, duration, price))

    for name, title, title_az, description_en, description_az in (
        ("Aylin Mammadova", "Stylist", "Saç ustası",
         "Classic cuts with a practical everyday finish.", "Gündəlik istifadəyə uyğun forma ilə klassik saç kəsimləri."),
        ("Leyla Hasanli", "Stylist", "Saç ustası",
         "Wash, blow-dry and approachable styling advice.", "Saç yuma, fen düzümü və gündəlik saç qulluğu üzrə məsləhətlər."),
        ("Murad Aliyev", "Barber", "Bərbər",
         "Classic short cuts and precise beard lines.", "Klassik qısa saç kəsimi və dəqiq saqqal konturları."),
    ):
        run(db, """
            UPDATE employee SET title_az=COALESCE(NULLIF(title_az,''),:title_az),
              bio_en=COALESCE(NULLIF(bio_en,''),:description_en),bio_az=COALESCE(NULLIF(bio_az,''),:description_az)
            WHERE business_id=:business AND name=:name AND title=:title AND bio_en='' AND bio_az=''
        """, business=business, name=name, title=title, title_az=title_az,
            description_en=description_en, description_az=description_az)


def curate_beauty_assignments(db, business):
    beauty = next(services for slug, _, _, services in CATALOG if slug == "beauty")
    for name, title, bio_en, bio_az, categories, *_ in WORKERS:
        if "beauty" not in categories:
            continue
        mismatches = beauty[2:] if title == "Nail technician" else beauty[:2]
        for en, az, _, _, duration, price in mismatches:
            remove_unbooked_assignment(db, business, (name, title, bio_en, bio_az), (en, az, duration, price))


def remove_unbooked_assignment(db, business, employee, service):
    name, title, bio_en, bio_az = employee
    en, az, duration, price = service
    run(db, """
        DELETE FROM employee_service es USING employee e, service s
        WHERE es.business_id=:business AND (e.business_id,e.id)=(es.business_id,es.employee_id)
          AND (s.business_id,s.id)=(es.business_id,es.service_id)
          AND e.name=:name AND e.title=:title AND e.bio_en=:bio_en AND e.bio_az=:bio_az
          AND s.name_en=:en AND s.name_az=:az AND s.duration=:duration AND s.price=:price
          AND NOT EXISTS (SELECT 1 FROM reservation r
              WHERE (r.business_id,r.employee_id,r.service_id)=(es.business_id,es.employee_id,es.service_id)
                AND (r.status='serving' OR (r.status IN ('pending','confirmed') AND r.ends_at>now())))
          AND NOT EXISTS (SELECT 1 FROM queue_ticket q
              WHERE (q.business_id,q.employee_id,q.service_id)=(es.business_id,es.employee_id,es.service_id)
                AND (q.status='serving' OR (q.status='called' AND q.call_expires_at>now())))
    """, business=business, name=name, title=title, bio_en=bio_en, bio_az=bio_az,
        en=en, az=az, duration=duration, price=price)
