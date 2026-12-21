# SmartBooking v1.2 release audit

The existing v1.1 implementation already uses tenant-scoped parameters and foreign keys, Argon2id, opaque sessions, private tracking tokens, and a partial PostgreSQL GiST exclusion constraint. Reservation and payment records already keep historical prices and integer amounts. The two-VM manifests, reverse proxy, tunnel, monitoring, and backup scripts are retained.

| Priority | Finding | Release action |
|---|---|---|
| Critical | Production could select a development tenant by slug if a demo database was copied into production. | Make tenant selection and readiness reject demo rows in production. |
| Critical | A service archived after queue entry could still be selected by dispatch. A walk-in also moved straight from waiting to serving. | Check service activity for walk-ins and track a bounded call window before starting service. Preserve priority for scheduled appointments. |
| High | Browser ICU abbreviated Azerbaijani month names as numeric month codes. Currency formatting differed across browsers. | Use explicit Azerbaijani calendar labels and keep integer qəpik through form submission. |
| High | The dashboard showed a fixed daily snapshot and lacked comparative charts. | Extend the owner dashboard with date-filtered PostgreSQL aggregates. Preserve operational-only staff access. |
| High | Legacy development demo specialties were overbroad. | Curate only known demo profiles, and keep qualifications required by existing reservations or active queue work. |
| Medium | The landing hero, catalog card alignment and mobile navigation needed polish. | Use a locally authored salon SVG, category icons, aligned cards, restrained motion and a responsive menu. |

Before approving a release, restore a checksummed pre-change archive into a disposable PostgreSQL database, run all migrations and verify preserved data and constraints. Execute integration tests, the production build, browser workflows, and infrastructure validation. Linux container execution and external deployment require an appropriate environment.
