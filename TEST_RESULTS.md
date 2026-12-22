## Database engineering contribution

- Reviewed `backend/app/`, Alembic revisions `0001`–`0003`, `infra/vm2/`, `docs/DATABASE.md`, `docs/OPERATIONS.md`, and the existing backup/restore scripts. Confirmed there is no separate SQLAlchemy ORM model file; schema definitions live in Alembic migrations and application queries use SQLAlchemy `Connection` with parameterized SQL.
- Added `docs/DATABASE_GUIDE_AZ.md`, `docs/DATABASE_ERD.md`, `infra/vm2/reports.sql`, and `docs/DATABASE_PRESENTATION_AZ.md`. ERD relationships were compared with migration foreign keys. Reports use the actual schema names and tenant-scoped read-only queries; no customer names or phone numbers are selected.
- Environment check: PowerShell `Get-Command psql,pg_isready,docker,gh -ErrorAction SilentlyContinue` returned no matching tools; `Get-Service *postgres*` found no PostgreSQL service. PostgreSQL version was therefore unavailable in this session. The new SQL was not executed against an isolated database. Production and the two VMs were not contacted. No migration, backup, production database, application logic or VM configuration was changed.
- `git fetch origin` succeeded and the branch base is the current `origin/main` revision. `git diff --cached --check` passed before the initial commit; a focused secret-pattern scan returned no matches in the contribution files. Commit `022737b` was pushed to `feature/database-engineering`. The pull request is being prepared and has not been merged.
# SmartBooking v1.2 test results

## Demonstration catalog and wizard layout · 22 December 2026

- Live authenticated API writes were restricted to the requested catalog, qualifications, opening hours and work shifts. Public GET checks verified eight bilingual services and their exact prices in qəpik, five active specialists, nine assignments, 35 shifts and seven business days. All 72 service, employee and date queries from 22 through 29 December inclusive returned 43–47 candidate start times per combination. The queue reported capacity with a wait until opening. No queue ticket, customer, payment or reservation was created during this update.
- Windows `npm.cmd test` passed 6 tests. `npm.cmd run build` passed TypeScript and Vite. Playwright in Google Chrome against the production build with the public catalog passed all four cases in `wizard-layout.spec.ts` across 390, 820, 1051, 1280 and 1920 px. Both steps were measured in AZ and EN, light and dark. The test stops before submitting any customer data.
- The existing VM2 database is PostgreSQL 16.16. No migration, restore, VM reboot or backend rebuild was required. The local run focused on the frontend. PostgreSQL tests and Docker checks run separately in [CI](https://github.com/Efsann/SmartBooking/actions/workflows/ci.yml).

## Public deployment verification · 22 December 2026, Asia/Baku

1. Windows `Resolve-DnsName` confirmed Cloudflare nameservers. Chrome showed an active zone, initially without records. The official Windows cloudflared 2026.12.2 download matched the release SHA-256. After browser authorization, `cloudflared tunnel create smartbooking` and `cloudflared tunnel route dns b2e387ad-b151-4f4c-b721-ff575b226f57 smartbooking.dpdns.org` succeeded. The DNS dashboard displayed the apex CNAME, Tunnel smartbooking, Proxied and TTL Auto.
2. Deployed Compose, Nginx and ingress template checksums matched the local files. The first one-off connector check could not claim the existing web container's .2 address. Isolated `cloudflared tunnel ingress validate` and `ingress rule` checks passed with networking disabled, matching the public host to http://web:8080 and unmatched hosts to 404. `nginx -t` and Compose config validation passed. The public overlay moved web to .3 before the connector claimed .2. A local request with an unlisted Host returned 421. No image rebuild or database migration was run.
3. `curl.exe` returned 308 for the public HTTP health URL and 200 with a ready response for HTTPS. Google Chrome driven by Playwright returned 200 for the frontend, health, readiness, catalog, queue and board. The initial smoke script flagged the expected anonymous /api/auth/me 401. The corrected check explicitly asserted that denial before login, then verified owner sign-in, dashboard, finance 200, the secure host-only HttpOnly SameSite=Strict cookie, logout, 401 after logout and 403 for an incorrect Origin. No unexpected page errors remained.
4. A scoped HTTPX test against the real public HTTPS API created one authorized test service and employee. A customer reservation was created, read in the admin list, tracked, rescheduled and cancelled. Queue registration, position, estimate, tracking and public privacy passed. The first ticket cleanup used a field absent from the admin list. A follow-up matched exactly one test ticket by service and customer labels and cancelled it. After reboot, authenticated reads verified both cancellations, both inactive catalog records and zero visible services and staff. No payment was added. No test history was deleted.
5. VM1 `sudo systemctl reboot` changed the boot identifier. Public readiness moved from HTTP 530 to 502 to 200 at 01:08:43 Baku time while Windows ports 18080, 8443 and 13001 had no listeners. Docker reported restart policy unless-stopped and four registered QUIC connections. `pg_stat_ssl` confirmed TLS 1.3 from VM1 to VM2 as sb_app. PostgreSQL 16.16 remained on 192.168.50.20:5432 and its backup timer remained active. Reopening private forwards and checking Kuma confirmed health, readiness and public HTTPS heartbeat status 1.
6. The configuration renderer produced the expected rules and rejected six malformed hostnames. `bash -n infra/vm1/activate-release.sh` and `git diff --check` passed. No new CI run, full test-suite rerun or test from a physically separate internet connection was performed for this deployment. The connector reported a receive-buffer warning during initial startup but registered all four connections.

## VirtualBox deployment · 21–22 December 2026, Asia/Baku

- Windows `VBoxManage list runningvms` and `showvminfo --machinereadable` identified both guests and the duplicated SSH forwarding rule. VM2 was changed to loopback 2223. SSH verified distinct machine identifiers and RSA, ECDSA and Ed25519 host keys. Both directions of `ping -c 2` passed. Both default routes remained on enp0s3.
- VM1 cloned GitHub main at `8e55a2c`. Docker Engine 29.1.3 and Compose 2.40.3 ran `docker compose --env-file /opt/smartbooking/state/deploy.env -f compose.production.yaml` with the full commit SHA as RELEASE_TAG. Commands included `--profile ops config --quiet`, `build api web`, `--profile ops run --rm -T --no-deps migrate` and `up --no-build -d --wait api web`. The first migration attempt could not read alembic.ini due to restrictive archive extraction. Re-extracting tracked code with umask 022 and rebuilding fixed it. Secrets remained private. Alembic reported 0003 (head).
- VM2 `pg_lsclusters`, `ss -lnt`, `sudo ufw status numbered`, PostgreSQL HBA rules and `pg_stat_ssl` confirmed PostgreSQL 16.16, 192.168.50.20:5432, VM1-only 192.168.50.10 access and TLS 1.3 for both sb_owner and sb_app. No inbound PostgreSQL NAT forwarding. No third host was available for an independent denied-client test.
- `systemctl start smartbooking-backup.service` and the supplied `restore.sh` verified a real checksummed backup in smartbooking_restore_1797882657 with schema 0003 and one business. The production timer is active. Its next scheduled overnight run was not observed.
- Production and demo use separate databases and roles. Only smartbooking_demo received `demo`, `demo-v11` and `demo-v12`. The initial catalog had 19 services and 9 employees. With E2E_ORIGIN=http://127.0.0.1:18080, PLAYWRIGHT_CHANNEL=msedge and the demo password supplied via process environment, `npm.cmd run test:e2e` passed **9/9** in 1.1 minutes. The suite created one more service. A separate HTTP test exercised admin booking create, list, time change and cancellation.
- After enabling UFW, a second SSH connection succeeded to each guest. Sequential `systemctl reboot` changed both boot IDs. Netplan addresses, UFW, PostgreSQL, Docker, the two timers and six containers recovered. `infra/windows/Connect-Lab.ps1` reopened the host tunnel. Verified HTTPS with the specific localhost certificate, successful login, dashboard, finance, logout and subsequent 401 in both environments. The demo still had 20 services and 9 employees. A real demo ticket was issued, tracked with a position and estimate, then cancelled and checked again. Queue dispatch during a shift was not exercised here.
- Uptime Kuma 2.5.12 reported both internal HTTP probes active with heartbeat status 1. Monitoring was configured after reboot. Public DNS, external HTTPS, Cloudflare Tunnel and GitHub deployment were outside the selected local scope. The prior pytest, Vitest and CI results below were not rerun as part of this infrastructure deployment.

## Desktop navigation regression

[CI job 156857853848](https://github.com/Efsann/SmartBooking/actions/runs/50825205252/job/156857853848) failed the document width assertion at `frontend/e2e/platform.spec.ts:177` on the Azerbaijani services page at 1280 px. The desktop navigation forced all links onto one row. Before the fix, local Playwright measured 1347 px of page width at 1280 px with 20 px root text. The new test failed against the old build at 1051 px with only 64% of the preferences control visible.

Local Windows verification after reproducing the issue used an isolated PostgreSQL 16.16 instance on loopback port 55436.

- Backend · `python -m pytest -q --tb=short` in `backend` with `TEST_DATABASE_URL` set to the isolated instance passed 17 tests with one Starlette deprecation warning.
- Frontend · `npm test` in `frontend` passed 6 tests. `npm run build` passed TypeScript and Vite.
- Browser · `npm run test:e2e` passed all 9 tests using Edge via Playwright against Nginx on port 8081, the production frontend build and FastAPI. Both the original 1280 px case and the new 1051 px and enlarged-text checks passed.

The two Linux Docker Compose builds and smoke tests run in GitHub Actions. They were not repeated locally. No VM deployment was performed.

## Git import checks

Before preparing the initial commit, `git ls-remote --symref` returned no references for the target repository. A byte comparison verified all 112 project files against the v1.2 review archive. `git check-ignore -v` confirmed exclusions for runtime storage, environment files, database backups, dependencies and frontend build output. This import used the existing release test results below. No database migration or server deployment was required.

## Application verification

Executed on 4 December 2026, Asia/Baku. Browser and integration runs used isolated test data. The existing local demo was upgraded after a verified backup and restore rehearsal.

| Check | Executed result |
|---|---|
| PostgreSQL integration, Windows PostgreSQL 18.3 | 17 passed. Covered credentials, roles, tenant boundaries, validation and rate limits, qualified booking, direct and concurrent overlap rejection, rescheduling, cancellation, breaks, queue priority, concurrent dispatch, calls and expiry, duplicate payments, finance, photos and demo isolation. |
| PostgreSQL integration, Windows PostgreSQL 16.16 | 17 passed on a separate loopback cluster using the deployment major version. |
| Frontend unit tests | 6 passed with Vitest. Verified Baku midnight, localized dates and professions, exact currency, working times and private link parsing. |
| TypeScript and production build | `tsc --noEmit` and Vite production build passed. |
| Browser acceptance | 8 passed against Nginx, FastAPI and PostgreSQL in Chromium via Microsoft Edge. Covered booking and private changes, owner login, admin, catalog, charts, QR, expenses, queue privacy, both languages and themes, and widths of 1440, 1280, 820 and 390 px. The suite checks JavaScript and console errors, unexpected network failures and horizontal overflow. |
| v1.1 backup and migration | SHA-256 checked, pre-release custom dump restored into a fresh database, then migrated from `0002` to `0003`. Business, employee, reservation, queue, payment, expense and audit counts matched `1 / 9 / 13 / 3 / 6 / 3 / 7`. The reservation exclusion constraint remained present. |
| Repository restore workflow | Ran `infra/vm2/restore.sh` against a separate local PostgreSQL database at revision `0003`. Matched business, reservation and audit counts. |
| Runtime database role | A limited database role made and tracked a booking. PostgreSQL denied schema creation and audit deletion. |
| Infrastructure configuration | Both Compose files including the production ops profile, both GitHub Actions workflows, VM1 and VM2 Bash scripts, and Nginx configuration passed their corresponding syntax or configuration checks. The official PostgreSQL 16.16 Bookworm image advertises Linux AMD64 and ARM64. |
| Dependency health | `npm audit` found 0 known advisories, OSV found 0 matches for 36 pinned Python packages, and `pip check` passed. |
| Local startup | Application on port 8080, FastAPI on 8000 and PostgreSQL on 55434 verified after the launcher exited. Nginx readiness, all eight client routes, catalog with 4 categories, 19 services and 9 specialists, existing demo owner and finance APIs were verified. |

Pytest reports one dependency deprecation warning from Starlette's TestClient and httpx. The Chromium launcher reported an environment color option warning. Earlier browser assertions exposed the 1280 px navigation overflow, an ambiguous cancellation selector and English weekday headers in the Azerbaijani calendar. The navigation, selector and calendar formatter were corrected.

## Reproduction

```sh
cd backend
python -m pytest -q
cd ../frontend
npm test
npm run build
npm run test:e2e
```

Set `TEST_DATABASE_URL` to disposable PostgreSQL. For browser tests, set `E2E_PASSWORD` to a disposable demo owner's password. Use `E2E_ORIGIN` for a running Nginx origin, or let Playwright launch Vite. See [local development](docs/LOCAL_DEVELOPMENT.md).

Docker engine builds and live Ubuntu VM, Cloudflare, GitHub-hosted runner, Uptime Kuma and VM reboot checks require the authorized deployment environment. No container build or external deployment ran on this Windows host.
