# SmartBooking v1.0 delivery plan

The MVP serves one active shop using a tenant-aware PostgreSQL schema. The customer can book, join the walk-in queue and track either with a private link. Shop staff run the queue and appointments. Owners maintain capacity, pricing and reporting.

| Milestone | Deliverable | Exit check |
|---|---|---|
| 1. Foundation | Tool inspection, repository guides, versioned database schema and seed path | Migration runs against PostgreSQL |
| 2. Backend | Catalog, availability, appointments, staff sessions and operations | API validation, authorization and schedule tests |
| 3. Frontend | Public and staff interfaces, localization, accessible forms and themes | Vite build, unit tests and browser navigation |
| 4. Operations | Priority dispatch, wait estimates, analytics, payments, CSV and QR | Booking-to-service and audit scenarios |
| 5. Infrastructure | Local Compose, two-VM release, tunnel, monitoring and backups | Compose and shell validation, plus deployment guide |
| 6. Quality | PostgreSQL concurrency, invalid-input, security and Playwright coverage | Recorded execution results |
| 7. Review | Runbooks, requirement review and group handoff | Every acceptance item has evidence or an explicit remaining check |

## Three-developer breakdown

| Developer | Owns | Reviews |
|---|---|---|
| 1 | PostgreSQL, Alembic, availability, transaction isolation and queue dispatch | Deployment database roles and restore procedure |
| 2 | React public and staff flows, accessibility, translations, calendar and Playwright | API contracts and state transitions |
| 3 | Sessions, auditing, CI, Compose, private networking, backups and monitoring | Security tests and the release checklist |

Agree on API changes together and have another developer review schema, authentication and deployment changes. Each student commits their own work.
