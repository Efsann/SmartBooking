# API specification

The API lives under `/api`. Local FastAPI exposes its OpenAPI document at `/api/openapi.json` and interactive documentation at `/api/docs`. Production hides those routes. Requests and responses use JSON, CSV downloads or bounded raster images. Date query parameters use `YYYY-MM-DD`, timestamps carry an offset, and amounts use integer qəpik.

| Public endpoint | Operation |
|---|---|
| GET /api/health, /api/ready | Process liveness and migrated database readiness |
| GET /api/catalog | Business profile, opening hours, categories, bilingual service descriptions and active specialists with qualifications and working hours |
| GET /api/availability | Slots for employee, service and business date |
| POST /api/bookings | Create a pending appointment |
| GET, POST /api/queue | Queue summary and walk-in registration |
| GET /api/queue/board | Public ticket numbers, wait estimate, completed tickets and specialist capacity |
| POST /api/track | Read a booking or queue status using its private token in the request body |
| POST /api/track/availability | Private token, specialist ID and business date. Calculates slots using the original visit duration |
| POST /api/track/reschedule | Private token, qualified specialist ID and aware start time |
| POST /api/track/cancel | Private token. Cancels an upcoming pending or confirmed appointment |
| POST /api/auth/login, /api/auth/logout | Manage an administrator session |
| GET /api/auth/me | Read the current user's session and role |

| Authenticated endpoint under `/api/admin` | Access | Contract |
|---|---|---|
| GET /bookings?start&end | Staff | Appointment and blackout records overlapping the inclusive local date range |
| GET /reservations?start&end | Staff | Paged appointments filtered by search query, status and specialist |
| GET /dashboard | Staff | Current-day booking and queue totals, upcoming appointments and specialist capacity. Finance fields require owner access |
| POST /bookings | Staff | Same input as public booking; creates a confirmed appointment |
| PATCH /bookings/{id}/time | Staff | Update `employee_id` and aware `starts_at`, preserving price and duration |
| PATCH /bookings/{id}/status, DELETE /bookings/{id} | Staff | Confirm, complete, cancel or mark no-show; DELETE cancels a pending or confirmed appointment |
| GET /queue?day | Staff | Date's walk-in tickets and any ticket in service |
| POST /queue/dispatch | Staff | `employee_id`; returns the selected `kind` and `id` |
| PATCH /queue/{id}/status | Staff | Complete a serving ticket or cancel one that is waiting |
| POST /payments/{kind}/{id} | Staff | `amount` and `method` for a completed appointment or ticket |
| GET /customers?query&offset, POST /customers | Staff | Paged customer directory and contact creation |
| PUT /customers/{id} | Staff | Update `name`, `phone` and `notes` |
| GET /customers/{id}/history?offset | Staff | Paged appointments and walk-ins with recorded payment history |
| GET, POST /employees; PUT, DELETE /employees/{id} | Owner | Roster and bilingual bios, `service_ids` qualifications, archive operations |
| GET, POST /services; PUT, DELETE /services/{id} | Owner | Bilingual names and descriptions, category, duration, price and active state |
| GET, POST /categories; PUT, DELETE /categories/{id} | Owner | Bilingual catalog categories. Removing a category leaves its services uncategorized |
| GET, PUT /employees/{id}/schedule | Owner | Shift rows with `weekday` (Monday is 0), `starts` and `ends` (minutes since midnight) |
| GET, POST /blocks; DELETE /blocks/{id} | Owner | Employee-specific blackouts with aware start and end instants |
| GET /analytics?start&end, /reports.csv?start&end | Owner | Date-bounded reservation totals, forecasts and collected payments |
| GET /finance?start&end&period, /finance.csv?start&end&period | Owner | Daily, weekly or monthly payments, forecast, expenses, net, cancellation counts, service, specialist and payment-method breakdowns |
| GET, POST /expense-categories; PUT, DELETE /expense-categories/{id} | Owner | Expense category CRUD. Reassign associated expenses before deleting a category |
| GET, POST /expenses; PUT, DELETE /expenses/{id} | Owner | Paged expense list and dated expense CRUD. GET supports date range and category |
| GET, PUT /profile | Owner | Shop name, address, phone, public links, bilingual descriptions and opening hours |
| GET, POST /accounts; PATCH /accounts/{id} | Owner | Staff account creation, email change, activation and password reset. Edits revoke that staff member’s sessions |
| GET, PUT /notifications | Owner | Paged delivery history and switches for Telegram appointment and queue alerts |
| GET /audit?offset | Owner | Paged, newest-first operational audit entries |

Public bookings accept `name`, `phone`, `service_id`, `employee_id` and `starts_at`. Walk-ins accept the same identity and service fields. Successful submissions return a private `token`. Send the token in the JSON body of tracking requests. Tracking and the public board omit customer identity and contact fields. The browser keeps the private token in the URL fragment. Rescheduling keeps the original visit's duration and price. Both customer changes require the appointment to be pending or confirmed and still in the future.

The session cookie is opaque and HttpOnly. Mutations require the configured web origin. Errors contain a stable `detail` code. Overlaps and state conflicts return 409, validation errors return 422, authentication and role failures return 401 and 403, and rate limits return 429 with `Retry-After`.

## v1.2 endpoint additions

| Method and route | Access | Behavior |
|---|---|---|
| `GET /api/admin/dashboard/insights?start=YYYY-MM-DD&end=YYYY-MM-DD&period=day` | Owner | Inclusive Baku date range up to 366 days. Returns actual and projected amounts, expenses, net, trends, status counts, services and employee performance. `period` also supports `week` and `month`. |
| `PUT /api/admin/employees/{id}/photo` | Owner | Raw JPEG, PNG or WebP with matching media type, up to 200 KiB. Returns `has_photo`. |
| `DELETE /api/admin/employees/{id}/photo` | Owner | Removes the profile image. |
| `GET /api/employee-photos/{id}` | Public | Returns the image of an active employee for the configured business. |
| `POST /api/admin/queue/dispatch` | Staff | Accepts `employee_id` and optional `mode` of `start` or `call`. The default dispatch starts the scheduled appointment or eligible walk-in. Call mode reserves an eligible walk-in for five minutes. |
| `PATCH /api/admin/queue/{id}/status` | Staff | Starts a valid call with `serving`, finishes it with `completed`, or releases a waiting or called ticket with `cancelled` or `skipped`. |

`GET /api/catalog` includes employee `title_az` and `has_photo`. The public queue board adds anonymous `called` ticket numbers. The private tracking endpoint returns the called or expired state without exposing customer contact details. Actual and projected financial fields are owner-only.
