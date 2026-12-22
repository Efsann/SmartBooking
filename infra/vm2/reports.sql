-- SmartBooking-ийн зөвхөн унших тайлангууд.
-- psql-ээр ажиллуулахдаа tenant-ийн UUID-г параметрээр өг:
-- psql -X -v business_id=<BUSINESS_UUID> -f infra/vm2/reports.sql
-- Доорх бүх асуулга tenant-ийн хүрээтэй. Хувийн customer нэр/утас гаргахгүй.

-- 1. Нийт appointment reservation; block-ийг тооцохгүй.
SELECT count(*) AS total_reservations
FROM reservation
WHERE business_id = :'business_id'::uuid AND kind = 'appointment';

-- 2. Baku бизнесийн өнөөдрийн appointment-ийн нийт тоо ба төлөв тус бүрийн тоо.
SELECT status, count(*) AS reservations
FROM reservation
WHERE business_id = :'business_id'::uuid
  AND kind = 'appointment'
  AND starts_at >= (date_trunc('day', now() AT TIME ZONE 'Asia/Baku') AT TIME ZONE 'Asia/Baku')
  AND starts_at < ((date_trunc('day', now() AT TIME ZONE 'Asia/Baku') + interval '1 day') AT TIME ZONE 'Asia/Baku')
GROUP BY status
ORDER BY status;

-- 3. Хийгдэж дууссан appointment-ийн тоо (kind-ийг ил тод шүүнэ).
SELECT count(*) AS completed_reservations
FROM reservation
WHERE business_id = :'business_id'::uuid AND kind = 'appointment' AND status = 'completed';

-- 4. Цуцлагдсан appointment-ийн тоо.
SELECT count(*) AS cancelled_reservations
FROM reservation
WHERE business_id = :'business_id'::uuid AND kind = 'appointment' AND status = 'cancelled';

-- 5. Baku сарын эхнээс одоо хүртэлх бүртгэгдсэн бодит төлбөр.
-- amount бүхэл qəpik; AZN-ийг 100-д хувааж гаргана. Forecast-ийг орлого гэж тооцохгүй.
WITH month_bounds AS (
    SELECT date_trunc('month', now() AT TIME ZONE 'Asia/Baku') AT TIME ZONE 'Asia/Baku' AS starts_at,
           now() AS ends_at
)
SELECT count(*) AS payment_count,
       coalesce(sum(p.amount), 0) AS revenue_qepik,
       coalesce(sum(p.amount), 0)::numeric / 100 AS revenue_azn
FROM payment p CROSS JOIN month_bounds b
WHERE p.business_id = :'business_id'::uuid
  AND p.paid_at >= b.starts_at AND p.paid_at < b.ends_at;

-- 6. Хамгийн их захиалсан үйлчилгээ: цуцалсан/no_show-ийг эрэлтэд оруулахгүй.
SELECT s.id AS service_id, s.name_az, count(*) AS reservations
FROM reservation r
JOIN service s ON (s.business_id, s.id) = (r.business_id, r.service_id)
WHERE r.business_id = :'business_id'::uuid
  AND r.kind = 'appointment'
  AND r.status NOT IN ('cancelled', 'no_show')
GROUP BY s.id, s.name_az
ORDER BY reservations DESC, s.name_az, s.id
LIMIT 10;

-- 7. Мэргэжилтний үзүүлэлт: appointment-ийн тоо болон түүнд холбогдсон бодит төлбөр.
-- Төлбөргүй reservation орлогод 0 нэмнэ; олон-олон join-оос давхар тоолохгүй.
WITH bookings AS (
    SELECT employee_id,
           count(*) AS total_reservations,
           count(*) FILTER (WHERE status = 'completed') AS completed_reservations,
           count(*) FILTER (WHERE status = 'cancelled') AS cancelled_reservations
    FROM reservation
    WHERE business_id = :'business_id'::uuid AND kind = 'appointment'
    GROUP BY employee_id
), receipts AS (
    SELECT r.employee_id, sum(p.amount) AS revenue_qepik
    FROM payment p
    JOIN reservation r ON (r.business_id, r.id) = (p.business_id, p.reservation_id)
    WHERE p.business_id = :'business_id'::uuid
    GROUP BY r.employee_id
)
SELECT e.id AS employee_id, e.name,
       coalesce(b.total_reservations, 0) AS total_reservations,
       coalesce(b.completed_reservations, 0) AS completed_reservations,
       coalesce(b.cancelled_reservations, 0) AS cancelled_reservations,
       coalesce(r.revenue_qepik, 0) AS revenue_qepik,
       coalesce(r.revenue_qepik, 0)::numeric / 100 AS revenue_azn
FROM employee e
LEFT JOIN bookings b ON b.employee_id = e.id
LEFT JOIN receipts r ON r.employee_id = e.id
WHERE e.business_id = :'business_id'::uuid
ORDER BY completed_reservations DESC, e.name, e.id;

-- 8. Үйлчлүүлэгчийн статистик: зөвхөн нийлбэр тоонууд; нэр/утсыг тайланд гаргахгүй.
SELECT count(*) AS customers,
       count(*) FILTER (WHERE created_at >= (date_trunc('day', now() AT TIME ZONE 'Asia/Baku') AT TIME ZONE 'Asia/Baku')
                         AND created_at < ((date_trunc('day', now() AT TIME ZONE 'Asia/Baku') + interval '1 day') AT TIME ZONE 'Asia/Baku'))
           AS customers_created_today,
       (SELECT count(DISTINCT r.customer_id)
        FROM reservation r
        WHERE r.business_id = :'business_id'::uuid AND r.kind = 'appointment'
          AND r.status = 'completed') AS customers_with_completed_appointment
FROM customer c
WHERE c.business_id = :'business_id'::uuid;

-- 9. Queue статистик: өнөөдрийн Baku өдрийн тасалбар ба төлөв; хувийн мэдээлэлгүй.
SELECT status, count(*) AS tickets,
       coalesce(sum(price), 0) AS ticket_value_qepik
FROM queue_ticket
WHERE business_id = :'business_id'::uuid
  AND day = (now() AT TIME ZONE 'Asia/Baku')::date
GROUP BY status
ORDER BY status;
