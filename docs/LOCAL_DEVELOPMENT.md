# Local development and testing

Use Node.js 24, Python 3.11–3.13 and PostgreSQL 16 or another supported PostgreSQL release with `btree_gist`.

For hot reload without app containers, start PostgreSQL independently or run `docker compose up -d db` with `.env` configured. Set `DB_PASSWORD` in your backend shell. If using local Compose, use the value of `POSTGRES_PASSWORD`. The backend defaults are host `127.0.0.1`, port `5432`, database and user `smartbooking`. Override with `DB_HOST`, `DB_PORT`, `DB_NAME` and `DB_USER`, or a local `DATABASE_URL`.

```sh
python -m venv .venv
# Bash: source .venv/bin/activate
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
cd backend
python -m alembic upgrade head
python -m app.cli demo
python -m app.cli demo-v11
python -m app.cli demo-v12
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --no-access-log --no-proxy-headers
```

In another terminal run `npm ci` and `npm run dev` from `frontend`. Open [the Vite URL](http://127.0.0.1:5173/) so the browser origin matches the backend default. Keep both terminals running. Vite proxies `/api` to port 8000.

| Check | Command | Prerequisite |
|---|---|---|
| Backend | `python -m pytest -q` in `backend` | Point `TEST_DATABASE_URL` at disposable PostgreSQL and permit schema creation and `btree_gist`. The suite creates and removes its own schema. |
| Frontend | `npm test` and `npm run build` in `frontend` | Run `npm ci` first. |
| Browser | `npx playwright install chromium`, then `npm run test:e2e` in `frontend` | Run the API with a fresh demo owner and set `E2E_PASSWORD` to its password. Playwright starts Vite. On Windows, `PLAYWRIGHT_CHANNEL=msedge` uses installed Edge. |
| Compose | `docker compose config --quiet`, then the README quick start and `/api/ready` | Docker Engine with Compose. |

Playwright creates records. Point it at a disposable database or a separate development tenant. The tests do not use production credentials.

## Existing Windows demo

Use `owner@example.test` and the local password chosen when the demo was initialized. Where this workspace was provisioned with the Windows demo launcher, the launching Windows account can copy its existing DPAPI-protected password to the clipboard. Run from the project root.

```powershell
Get-Content -Raw .local/demo-runtime/admin-password.dpapi |
  ConvertTo-SecureString | ConvertFrom-SecureString -AsPlainText | Set-Clipboard
```

Paste into the local [staff portal](http://127.0.0.1:8080/admin) and clear the clipboard with `Set-Clipboard -Value ''`. A fresh installation uses the password you enter at the demo prompt. The DPAPI file is machine-local and omitted from release archives.
