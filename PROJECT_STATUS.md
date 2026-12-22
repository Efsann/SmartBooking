## Database engineering contribution

Created Azerbaijani database architecture/runbook documentation, a Mermaid ER diagram derived from Alembic revisions `0001`–`0003`, tenant-scoped read-only PostgreSQL reports, and a presentation Q&A/speech. Reviewed the actual SQL data access layer (SQLAlchemy `Connection`, not ORM model classes) and existing backup/restore design. No production database, migration, business logic, or VM was changed. The current Windows work environment has no local PostgreSQL client/service or Docker, so the added reporting SQL has not been executed against an isolated database. The feature branch is based on the fetched current `origin/main`; commit `022737b` was pushed to `feature/database-engineering`. A pull request is being prepared and has not been merged.
# SmartBooking release status

## University demonstration · 22 December 2026

The public catalog now has eight active services, five fictional specialists, four categories and nine qualified combinations. The owner API configured 09:00–21:00 every day in Asia/Baku. All 72 availability checks across eight days returned slots. No customer, booking or payment was created for this update. The production booking wizard uses fixed 36 px markers with compact labels on phones. See [test evidence](TEST_RESULTS.md) and the [presentation checklist](docs/UNIVERSITY_LAB_CHECKLIST_AZ.md).

## Public deployment · 22 December 2026, Asia/Baku

[SmartBooking](https://smartbooking.dpdns.org/) is served through the persistent Cloudflare named tunnel `smartbooking` on VM1. The live containers use the existing 8e55a2c application images and the public Compose overlay. PostgreSQL remains on VM2. Public access recovered automatically after a VM1 reboot while all three Windows SSH forwards were absent. The private demo and monitoring forwards were then restored. All three Kuma probes reported UP.

Chrome sign-in, finance, cookie attributes, logout and origin checks passed. The earlier public HTTPS checks used one isolated test service and employee. Both were deactivated and their transactions remain cancelled. They are separate from the active university catalog. VM1 had about 1.2 GB free. See [the current deployment diagram](docs/VIRTUALBOX_AZ.md) and [results](TEST_RESULTS.md).

## Two-VM lab · 22 December 2026, Asia/Baku

Deployed main at `8e55a2c` to the two existing Ubuntu 24.04.5 guests. VM1 runs the production Compose web and API services, a local TLS endpoint, Uptime Kuma and a separate development demo stack. VM2 serves PostgreSQL 16.16 on the internal network with verify-full TLS, separate database roles and scheduled backups. Both guests recovered after individual reboots. The restored database, preserved accounts and catalog, 9 browser tests, booking CRUD, live queue registration and both monitoring probes were checked. See [verification](TEST_RESULTS.md) and [operator guide](docs/VIRTUALBOX_AZ.md).

The first lab stage was private. The subsequent public deployment above added DNS and HTTPS. Windows SSH forwarding must be reconnected after a guest restart only for private lab use. VM1 had about 1.3 GB free before the tunnel image was installed.

## Desktop navigation fix

The Azerbaijani navigation now wraps between links when the header runs out of space. The original 1280 px overflow assertion remains in place. Local verification passed with 17 backend tests, 6 frontend unit tests, the TypeScript and Vite build, and 9 Playwright tests including a new regression at the desktop breakpoint and with enlarged text. See [test results](TEST_RESULTS.md) and [CI runs on main](https://github.com/Efsann/SmartBooking/actions/workflows/ci.yml?query=branch%3Amain). No database, infrastructure or deployment changes were needed.

## Initial Git import

The local source matched all 112 files in the verified v1.2 review archive before repository preparation. The initial branch is `main`. Only blank credential templates belong in Git. Runtime credentials, local database clusters and recovery files stay outside the repository. Deployment requires a separate manual workflow.

## v1.2 release — 4 December 2026

| Workstream | Status |
|---|---|
| Customer product | Responsive emerald customer pages, original salon illustration, bilingual catalog and team cards, complete reservation review, and private booking changes. |
| Administration | Dashboard period filters, six database-driven charts, owner finance controls, calendar, staff queue call/start/skip, bilingual employee titles and optional photos. |
| Database and privacy | Verified pre-release backup and independent restore. Migration `0003` preserves the reservation exclusion constraint and reviewed business, reservation, queue and payment counts. Production refuses demo tenants. |
| Finance | Payment uniqueness and exact qəpik entry. Actual payments, forecasts, expenses, net and CSV are calculated from PostgreSQL. |
| DevOps and course materials | Two Ubuntu VM topology with private PostgreSQL. Checked Compose, Nginx, workflow and shell configuration. Architecture, schema, rollout, rollback, team and presentation guides included. |
| Local application | Nginx at `127.0.0.1:8080`, FastAPI at `127.0.0.1:8000`, PostgreSQL on `127.0.0.1:55434`. Version, readiness and demo owner sign-in verified. |

The source release and local verification are complete, with executed evidence in [TEST_RESULTS.md](TEST_RESULTS.md). Production acceptance remains open on the two authorized Ubuntu VMs, including Docker builds, VM network and TLS, Cloudflare DNS and HTTPS, monitoring and restart drills. Use the [final checklist](docs/FINAL_CHECKLIST.md) to record those checks.

## v1.1 local release

| Milestone | Result |
|---|---|
| Audit and recovery | Prioritized upgrade plan recorded. A pre-upgrade archive was restored into an isolated database, migrated to `0002` and checked against the original business, staff, service, appointment, customer and payment counts. The PostgreSQL reservation exclusion constraint remained present. |
| Customer and scheduling | Landing page, searchable bilingual catalog, specialist profiles and hours, five-step booking, token-based changes, and public queue display. Availability, writes, rescheduling, queue estimates and dispatch use the same tenant-scoped qualifications. |
| Staff and finance | Responsive navigation, operational dashboard, reservations, customer history, staff accounts, business profile, notifications, expenses and financial breakdowns are connected to the API. |
| Local launch | Took a fresh checksummed cutover backup, migrated the original local demo cluster and restarted the loopback API. The running demo serves 4 categories, 19 services and 9 staff profiles. The original demo owner sign-in, required pages, database readiness and finance endpoint were verified. |

### Executed v1.1 checks

- **Pytest** — 12 PostgreSQL integration tests passed. One test-client deprecation warning remains.
- **Frontend** — TypeScript and Vite production build passed. Three Vitest tests passed.
- **Playwright** — Four acceptance tests passed against the production bundle through Nginx, using Microsoft Edge. The suite exercised mobile and desktop, both languages and themes, private rescheduling and cancellation, the public queue display, owner sign-in, calendar, service editing flow, QR download and expense recording. Browser errors were collected in every scenario. The first pass found FullCalendar’s embedded font blocked by CSP, and the final pass cleared the checks after allowing inline font data.
- **Infrastructure** — Both Compose configurations and both GitHub Actions definitions passed local static validation. The migration rehearsal applied runtime grants on the isolated restore.

### Remaining target-environment checks

Run the Linux container build and CI jobs, verify the privately networked Ubuntu VMs and DB TLS, activate the authorized release, and exercise Cloudflare HTTPS, Uptime Kuma, scheduled backups and rollback. Telegram configuration and delivery require the business’s authorized chat and bot. No external deployment was performed.

## v1.0 baseline

The project started in an empty workspace. Development and validation use Windows, Node 24.21, npm 11, Python 3.11 and a workspace-local PostgreSQL 18.3 instance. Windows has no Docker Engine or installed WSL distribution. Compose is available as a standalone configuration validator.

Percentages describe each milestone's implementation and verification together. Deployment and publication require separate authorization.

| Milestone | Progress | Completed | Remaining |
|---|---:|---|---|
| 1. Foundation | 100% | Guides, schema, development seed and applied Alembic migration | |
| 2. Backend | 100% | Public APIs, admin sessions, scoped operations and scheduling | |
| 3. Frontend | 100% | React public and staff flows, FullCalendar, localization, persisted preferences and final browser checks | |
| 4. Operations | 100% | Priority dispatch, live tracking, wait estimates, analytics, payments, CSV, QR and audit logs | |
| 5. Infrastructure | 90% | Two-VM deployment assets, Compose, Nginx, cloudflared, Kuma, recovery scripts and CI. Both configurations, image architectures, reverse proxy and local database recovery were verified. | Run the Linux container matrix and the authorized two-VM acceptance checks. |
| 6. Quality | 100% | Final Pytest, Vitest, Playwright, dependency audits, runtime-role and recovery checks | |
| 7. Review | 100% | Installation guides, diagrams, team breakdown, requirement review and evidence below | |

## Milestone verification

1. PostgreSQL 18.3 applied revision `0001`. The seed generated staff, bilingual services and shifts for the development business.
2. Seven Pytest integration tests passed against PostgreSQL 18.3. Two overlapping API requests produced one booking and one 409. Independent direct database writes produced one committed record, and PostgreSQL rejected a retry against the committed appointment. Tests also covered authentication, origin, rate limits, tenant isolation and invalid input. The suite emitted one Starlette test-client deprecation warning.
3. The production Vite and TypeScript build passed, as did three Vitest tests. Browser QA exposed a FullCalendar range update loop and ambiguous form labels. After corrections and dependency updates, all three Playwright scenarios passed using installed Microsoft Edge against the built bundle served by local Nginx.
4. Integration tests verified due-appointment priority, queue position, private tracking, historical price, actual versus projected revenue, CSV and audits. Browser tests verified mobile booking and tracking, saved Azerbaijani and dark mode preferences, owner sign-in, calendar, service creation, QR download and sign-out.
5. Docker Compose v5.7.0 validated both configurations. Bash parsed all operations scripts and actionlint passed both workflows. All pinned container images publish Linux AMD64 and ARM64 manifests. Native Nginx checked SPA routing, readiness and the content security policy with Windows-specific paths and loopback upstream settings.
6. The least-privilege application database account created and tracked a booking and was denied schema creation and audit deletion. A real `pg_dump` made a checksummed archive. The repository restore script restored it into a new database with matching business, reservation and audit counts. The VM2 backup timer and timer-invoked shell wrapper still require the Ubuntu check. The updated npm lockfile reported zero advisories, OSV matched zero of 36 pinned Python packages, and `pip check` passed.
7. The local, architecture, API, deployment and operations documents were reviewed against the requirements. See [acceptance evidence](docs/ACCEPTANCE.md).

## Pending deployment acceptance

Windows had no Linux Docker daemon. Compose container startup, Linux CI runner jobs, named Cloudflare Tunnel and HTTPS, VM2 private network and verified DB TLS, off-host backup, Uptime Kuma configuration, Telegram delivery, and reboot and release rollback drills remain target-environment checks. Incremental infrastructure cost depends on access to two existing VMs and an existing Cloudflare-managed hostname.

## Local demo startup

The Windows demo was started with Nginx serving the built React frontend at `http://127.0.0.1:8080/`, FastAPI on loopback port 8000, and a separate PostgreSQL demo cluster on loopback port 55434. The booking page, staff portal, database readiness, seeded catalog, and demo owner sign-in were verified. All three services remained running after the launcher exited.
