# Acceptance criteria

| Area | Acceptance check |
|---|---|
| Public UI | Mobile and desktop users book and track in English and Azerbaijani. Theme and language survive reloads. Forms support keyboard use and announce errors. |
| Calendar | Only working-hour slots within the booking window appear. Pending and confirmed appointments and blocks remove capacity. Two simultaneous requests for the same slot yield one successful booking. |
| Queue | Walk-ins receive unique numbers and private status links. On-duty staff can start and finish service. Due appointments take priority and upcoming bookings limit walk-in dispatch. |
| Administration | Login and logout are functional. Staff privileges cannot mutate owner-only settings. Owners have employee, service, schedule and blackout controls. Staff can maintain bookings and customer records. |
| Finance | The booked price survives catalog changes. Forecast and actual payment totals use different sources. Analytics, CSV and audit records use stored data. |
| Privacy | Public APIs never return phones, passwords or personal customer details. Tracking requires an unguessable secret. Security-sensitive endpoints are rate-limited. |
| Infrastructure | Local Compose works end to end. Exactly two Ubuntu VMs host the release. PostgreSQL is bound privately and accepts the app host over verified TLS. The named tunnel is the public ingress. |
| Recovery | Services restart, health is monitored, logs rotate, backups can be restored, and the rollback runbook names the required release and database checks. |
| Verification | Pytest, Vitest, Playwright, production build and infrastructure checks have recorded results. External deployment checks require authorized infrastructure. |

## Reviewed evidence

| Requirement group | Evidence |
|---|---|
| Features 1–12 | Public UI, bilingual catalog, preferences, booking and private tracking exercised in Playwright. PostgreSQL tests cover availability, queue estimates and ticket codes. |
| Features 13–21 | Pytest verifies roles, customer changes, schedule validation and blackouts. Playwright exercises login and calendar. The admin portal supplies roster, schedule, service, booking and customer operations. |
| Features 22–27 | Tests verify price snapshots, separate recorded payments, projected totals, audit and CSV. Playwright downloads the QR. Telegram uses optional deployment credentials. |
| Data and security | The overlapping-writes tests exercise the PostgreSQL invariant, and role tests validate database permissions, cookie behavior, invalid origin, rate limits, tenant scope and private tracking responses. |
| Deployment and recovery | Both Compose definitions and GitHub workflows passed static validation. Nginx served the production build and real API locally. A real database archive restored with matching counts. See the target-environment checks in [PROJECT_STATUS.md](../PROJECT_STATUS.md). |
| Cost and scope | One active tenant uses free software and two Ubuntu VMs in the deployment design. A 0 AZN incremental cost requires existing VM capacity and a hostname in an existing Cloudflare-managed domain. |
