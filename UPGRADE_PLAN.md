# SmartBooking v1.1 upgrade plan

The v1.0 review found a working PostgreSQL scheduling invariant, same-origin session authentication, a public booking form, a private tracker, queue dispatch, and operational Admin screens. The catalog assumes all employees can provide all services. Trackers are read-only. Existing reports record payment and booking totals separately and have no expenses. The local demo uses an isolated PostgreSQL instance with a built React bundle behind Nginx.

| Order | Work | Acceptance check |
|---|---|---|
| 1 | Back up the running database and add tenant-scoped categories, skills and profiles | Restore/inspect the backup, migrate safely and preserve existing booking prices and constraints |
| 2 | Deliver customer discovery, a booking wizard, private changes, queue displays and a new staff overview | Qualify every booking and dispatch, protect private data, and verify public and staff paths |
| 3 | Add expense and finance operations, customer history, staff accounts, settings and notification records | Owner-only changes, genuine database totals, and accurate report exports |
| 4 | Add a repeatable development dataset and run regression, integration, browser and deployment configuration checks | Record actual test outcomes, start the verified local release and document external checks |

Use an additive Alembic revision. Backfill existing employee and service pairs so current appointments remain valid. Employee shifts remain the scheduling authority, while business hours serve as public information. Keep the two-VM design and migrate in the existing one-off release container.
