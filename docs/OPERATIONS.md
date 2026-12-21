# Operations, recovery and rollback

## Routine operations

- `/api/health` checks whether FastAPI handles requests. `/api/ready` requires the expected Alembic revision and an active business.
- API and Nginx logs use JSON and omit raw URLs, request bodies, tracking tokens and customer details. Use `docker compose logs`. Production Docker logs rotate at 10 MB with five files retained. On VM2 verify Ubuntu's packaged PostgreSQL logrotate policy and keep SQL statement logging disabled.
- Install `infra/vm1/smartbooking-cleanup.{service,timer}` under `/etc/systemd/system/`. Run `systemctl daemon-reload` and `systemctl enable --now smartbooking-cleanup.timer` to expire old sessions, rate counters, previous-day waiting tickets and elapsed calls. An expired call stops appearing on the board immediately, before the timer persists its terminal state. The job marks unchecked pending or confirmed appointments as no-shows after a 30-minute grace period. Staff can also mark missed appointments through Reservations.
- Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` together in VM1's runtime env and recreate the API to enable optional staff alerts. Alerts send appointment time or ticket code after the database commit. Delivery has a three-second timeout and is best effort.

## Backup and restore on VM2

```sh
sudo install -d -m 0755 /opt/smartbooking/bin
sudo install -d -m 0700 -o postgres -g postgres /var/backups/smartbooking
sudo install -m 0755 infra/vm2/{backup,restore}.sh /opt/smartbooking/bin/
sudo install -m 0644 infra/vm2/smartbooking-backup.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now smartbooking-backup.timer
sudo systemctl start smartbooking-backup.service
sudo systemctl status smartbooking-backup.service
```

The timer runs at 02:30 Baku time. Backups have a SHA-256 checksum and 14-day local retention. Keep them separate from release artifacts and Git. Copy them to approved encrypted storage off VM2 for machine-loss recovery. Take a fresh backup before a schema migration.

1. Run `sudo -u postgres /opt/smartbooking/bin/restore.sh /var/backups/smartbooking/<dump-file> smartbooking_restore_drill`. The script verifies the checksum, restores to a fresh isolated database and checks the revision and business table. Check representative appointment, queue, payment and audit counts. A failed restore leaves a labeled database for inspection.
2. For authorized cutover, stop VM1 writes and verify sessions have drained. From VM2, connect to `postgres` as the local operator. Rename the live database to a dated recovery name and rename the tested restore to `smartbooking`. Reapply runtime grants through `python -m app.cli grant-runtime` in the matching migration container. Activate the matching release and verify data and HTTPS. Writes after the backup may require reconciliation.

## Application rollback

1. Inspect the failing release's logs, health and readiness responses, VM2 connectivity and `alembic_version`.
2. If the prior release supports that revision, run `flock -w 120 /opt/smartbooking/deploy.lock /opt/smartbooking/bin/activate-release.sh <previous-sha> --rollback` as the deploy user. The script starts retained images and changes the active pointer after readiness. On failed activation it also attempts this rollback automatically.
3. If the prior release requires a different schema, use a tested forward migration or the approved restore procedure. Production readiness checks the exact revision. Preserve the failed source, logs and backups through incident review.
4. Confirm public HTTPS, login, availability, tracking and monitoring after recovery. Record the restored point and affected writes.
