# SmartBooking v1.2 test results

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
