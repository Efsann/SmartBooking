# Three-student workflow

Use one shared repository and one working copy per student. Team members install their own dependencies, run a private PostgreSQL instance and set their own local credentials. Share migration scripts and canonical demo fixtures through Git. Keep passwords, database dumps and host state in each student's approved private storage.

| Student | Responsibility | Files and evidence |
|---|---|---|
| 1, Team Lead and Full-stack | Own repository settings, releases, UI and API integration, Cloudflare DNS and the final review. | `frontend/`, `backend/app/`, `README.md`, `PROJECT_STATUS.md`. Demonstrate booking, queue tracking, finance and localized layouts. Verify the approved DNS and HTTPS route with Student 2. |
| 2, Application Server Engineer | Own VM1, Compose, Nginx, deployment, CI/CD, Uptime Kuma and reboot checks. | `frontend/Dockerfile`, `backend/Dockerfile`, `frontend/nginx.conf`, Compose files, `infra/vm1/`, `.github/workflows/`. Record health checks and recovery after reboot. |
| 3, Database Engineer | Own VM2, PostgreSQL roles, TLS, private IP firewall, migrations, backup and restore. | `backend/migrations/`, `backend/runtime-grants.sql`, `infra/vm2/`, `docs/DATABASE.md`. Demonstrate exclusion constraints, rejected unauthorized connections and a restore into a fresh database. |

Each student replaces `ORG` with the approved organization and chooses a branch for their own work, such as `feature/reservation-polish`, `infra/vm1-deploy` or `db/vm2-restore-drill`.

```sh
git clone https://github.com/ORG/SmartBooking.git
cd SmartBooking
git switch main
git pull --ff-only origin main
git switch -c feature/reservation-polish

git status --short
git diff
git add frontend/src/BookingWizard.tsx
git diff --cached
git commit -m "Improve reservation confirmation"
git push -u origin HEAD
gh pr create --base main --head "$(git branch --show-current)" --fill
```

Each student substitutes the exact paths and a commit message that reflects their actual changes. The `gh` command assumes GitHub CLI authentication, and the equivalent pull request can be opened from GitHub's branch page.

Synchronize a branch with the latest protected `main` after committing or stashing local changes. Use one reviewer from a related role, attach executed checks and wait for CI before merging.

```sh
git fetch origin
git merge origin/main
git push

git switch main
git pull --ff-only origin main
```

Student 1 verifies the combined release commit. Student 3 first backs up VM2. Student 2 then activates the approved release on VM1 and confirms both health endpoints. Each student records their own commands, checks and pull request. Never manufacture contributions or share a Git identity.
