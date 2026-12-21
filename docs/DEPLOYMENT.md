# Two-VM installation and deployment

## Active SmartBooking tunnel

The deployed zone is `smartbooking.dpdns.org`. The named tunnel `smartbooking` has UUID `b2e387ad-b151-4f4c-b721-ff575b226f57`. Its proxied apex CNAME points to `b2e387ad-b151-4f4c-b721-ff575b226f57.cfargotunnel.com`. This is an existing installation. Do not repeat tunnel creation, database bootstrap or seeding. Follow the [Azerbaijani operator guide](VIRTUALBOX_AZ.md) for the private lab endpoints.

VM1 runs the original production file plus the [public overlay](../infra/vm1/compose.public.yaml) installed in `/opt/smartbooking/state`. The deployment account owns that private directory. The actual image runs as 65532. Its tunnel JSON is 0440 and the container has the file's numerical group as a supplementary group through `SMARTBOOKING_CREDENTIAL_GID` in deploy.env. The Cloudflare account certificate stays on the operator workstation. Keep the connector JSON, local account certificate, Windows DPAPI files and database secrets outside the repository.

Use these checks on VM1. Avoid printing the expanded Compose configuration because it includes passwords.

```bash
cd /opt/smartbooking/current
export SMARTBOOKING_STATE_DIR=/opt/smartbooking/state
export RELEASE_TAG="$(basename "$(readlink -f /opt/smartbooking/current)")"
state=$SMARTBOOKING_STATE_DIR
compose=(docker compose --env-file "$state/deploy.env" -f compose.production.yaml -f "$state/compose.public.yaml")
"${compose[@]}" --profile ops config --quiet
"${compose[@]}" ps
docker network inspect smartbooking_ingress --format '{{range .Containers}}{{.Name}} {{.IPv4Address}} {{end}}'
curl -fsS https://smartbooking.dpdns.org/api/ready
```

The original Docker network assigned .2 dynamically to web. The overlay reserves 172.30.243.3 for web and leaves 172.30.243.2 exclusively for the trusted connector. For a new release, review the Nginx and tunnel templates, stage the overlay, and run the [renderer](../infra/vm1/render-public.py) against that release. Set APP_ORIGIN in both production environment files to `https://smartbooking.dpdns.org`. Keep the demo configuration separate. Check the rendered files before recreating their containers. When replacing a bind-mounted file by rename, recreate the consuming container so it sees the new inode.

```bash
python3 "$state/render-public.py" "$PWD" "$state" smartbooking.dpdns.org b2e387ad-b151-4f4c-b721-ff575b226f57
docker run --rm --network none --read-only --cap-drop ALL \
  -v "$state/cloudflared.yml:/etc/cloudflared/config.yml:ro" cloudflare/cloudflared:2026.3.0 \
  tunnel --config /etc/cloudflared/config.yml ingress validate
"${compose[@]}" up -d --no-build --wait --wait-timeout 240 api web
"${compose[@]}" up -d --no-deps --no-build tunnel
```

Use the overlay consistently for maintenance. The checked-in release helper now detects the overlay in state. An older installed release helper must be updated before the next automated release. For emergency isolation, stop only the connector with `"${compose[@]}" stop tunnel`. Restore with `"${compose[@]}" up -d --no-deps --no-build tunnel` after verification. The host and both VMs must stay powered and connected. A Windows SSH forward is needed only for private management and the separate demo.

Use exactly two Ubuntu 24.04 LTS virtual machines on a private IPv4 network. This architecture can have 0 AZN incremental infrastructure cost if the students have two existing lab or tuition-covered VMs and an existing Cloudflare-managed domain or delegated hostname. No new domain, paid API or managed database is needed under those conditions.

| Machine | Services | Network |
|---|---|---|
| VM1 | Nginx and React, FastAPI, cloudflared, Uptime Kuma | Outbound Cloudflare, registries and VM2 PostgreSQL, plus approved administrative SSH |
| VM2 | PostgreSQL 16 and scheduled backups | Private PostgreSQL for VM1 and separately approved administration |

Use AMD64 or ARM64 Ubuntu with matching native packages. Keep the deployment network clear of Docker ingress subnet `172.30.243.0/28`. If it overlaps, change Compose ingress IPAM and Nginx's single trusted tunnel connector IP together.

Development Compose and CI pin PostgreSQL 16.16. The suite also ran on the existing Windows PostgreSQL 18.3 instance and on a separate PostgreSQL 16.16 test instance. VM2 should use its PostgreSQL 16 backup tools and restore into the same major version during a rollback. [PostgreSQL 16.16 release notes](https://www.postgresql.org/docs/release/16.16/)

## 1. Prepare VM2

1. Install `postgresql-16 postgresql-contrib openssl` and enable PostgreSQL at boot.
2. Create a private CA and an SSL server certificate on a trusted operator workstation. Preserve the CA private key offline. The certificate must contain DNS SAN `db.smartbooking.internal`.

```sh
umask 077
openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -nodes \
  -keyout db-ca.key -out db-ca.crt -subj "/CN=SmartBooking Database CA"
openssl req -new -newkey rsa:3072 -nodes -keyout server.key -out server.csr \
  -subj "/CN=db.smartbooking.internal"
printf 'subjectAltName=DNS:db.smartbooking.internal\nextendedKeyUsage=serverAuth\n' > server.ext
openssl x509 -req -in server.csr -CA db-ca.crt -CAkey db-ca.key -CAcreateserial \
  -out server.crt -days 180 -sha256 -extfile server.ext
```

3. Install `server.key` and `server.crt` under `/etc/postgresql/16/main/tls/` on VM2. Give `postgres` ownership of the private key and mode `0600`. Save [postgresql.conf.example](../infra/vm2/postgresql.conf.example) as `/etc/postgresql/16/main/conf.d/90-smartbooking.conf` and replace the private bind address. Back up the packaged `pg_hba.conf`, then install [the access rules](../infra/vm2/pg_hba.conf.example) with VM1's private address and the postgres local peer rule.
4. Permit TCP 5432 from only VM1's private IPv4 in both VM2's firewall and the infrastructure firewall. Preserve approved access for administrators. Restart PostgreSQL and verify the private listener with `sudo ss -ltnp`.
5. Run `sudo -u postgres psql -X -f infra/vm2/bootstrap.sql` once. Generate different passwords for `sb_owner` and `sb_app` and supply them at the hidden prompts. The former owns the schema, and the latter runs the application. Install scheduled backups as described in the [operations guide](OPERATIONS.md).

For UFW on VM2, set the private management and VM1 addresses in your shell before applying the rules. Verify authorized SSH from a second terminal before leaving the first session.

```sh
sudo ufw allow from "$MANAGEMENT_CIDR" to any port 22 proto tcp
sudo ufw allow from "$VM1_PRIVATE_IP" to "$VM2_PRIVATE_IP" port 5432 proto tcp
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw enable
sudo ufw status numbered
```

Remove any inherited broad PostgreSQL rule during the approved setup. Match the VM1 source address in PostgreSQL's access rules and verify connections from VM1 and from an unrelated host. Keep PostgreSQL 16 current through Ubuntu security updates.

## 2. Prepare VM1 and the named tunnel

Install Docker Engine and Compose 2.30 or later from Docker's Ubuntu apt repository. Enable Docker using `sudo systemctl enable --now docker`. Create a dedicated `smartbooking-deploy` account with a shell and Docker access. Docker access is root-equivalent, so restrict this account to trusted release operators and the forced deployment command.

```sh
sudo install -d -m 0750 -o smartbooking-deploy -g smartbooking-deploy /opt/smartbooking
sudo install -d -m 0700 -o smartbooking-deploy -g smartbooking-deploy \
  /opt/smartbooking/incoming /opt/smartbooking/releases /opt/smartbooking/state \
  /opt/smartbooking/state/secrets
sudo install -d -m 0755 /opt/smartbooking/bin
sudo install -m 0755 infra/vm1/{receive-release,activate-release,cleanup}.sh /opt/smartbooking/bin/
```

Copy `infra/vm1/deploy.env.example`, `runtime.env.example` and `migration.env.example` to `/opt/smartbooking/state/` with names `deploy.env`, `runtime.env` and `migration.env`. Give them mode `0600` and owner `smartbooking-deploy`. Set VM2's private address, the exact HTTPS origin and each database password. Install the public `db-ca.crt` in `state/secrets/` with mode `0644` to allow the nonroot API container to verify PostgreSQL.

On an authorized workstation with Cloudflare CLI access, create the named tunnel and DNS route.

```sh
cloudflared tunnel login
cloudflared tunnel create smartbooking
cloudflared tunnel route dns smartbooking booking.your-existing-domain.example
```

Copy the tunnel's UUID credential file to `state/secrets/tunnel-credentials.json`. For the standard container use mode `0440` with the deployment account as owner and group `65532`, or verify the image UID/GID for your setup. Keep the account certificate on the authorized workstation. Fill in the UUID and public hostname in `state/cloudflared.yml` using `infra/vm1/cloudflared.example.yml`. Make it readable by the container with mode `0444` inside the private state directory. Permit the connector's required outbound traffic. Verify Cloudflare's edge certificate and enable HTTPS redirection. Leave cache overrides disabled for `/api/*`. The web origin and Kuma bind to VM1 loopback.

## 3. Bootstrap the first release

Transfer the reviewed source by an approved channel to `/opt/smartbooking/releases/<commit-sha>`. Run the commands from that directory as `smartbooking-deploy`.

```sh
export RELEASE_TAG='<commit-sha>'
export SMARTBOOKING_STATE_DIR=/opt/smartbooking/state
compose=(docker compose --env-file "$SMARTBOOKING_STATE_DIR/deploy.env" -f compose.production.yaml)
"${compose[@]}" build api web
"${compose[@]}" --profile ops run --rm --no-deps migrate
"${compose[@]}" --profile ops run --rm --no-deps migrate \
  python -m app.cli init --name 'Your shop' --email 'owner@your-domain.example'
/opt/smartbooking/bin/activate-release.sh "$RELEASE_TAG" --rollback
```

Choose the owner password at the prompt. In future, use the same one-off migration container with `python -m app.cli user --email <address> --role staff` to add staff or `python -m app.cli user --email <address> --reset` to reset a password and revoke existing sessions. Configure staff, schedules and services in the owner portal.

## 4. Configure approved releases

Protect `main` and require CI. Set up a GitHub `production` environment restricted to `main`. Configure required approval where the repository plan permits it. The workflow is manually dispatched and checks the exact commit before sending a checksummed archive over host-key-pinned SSH.

On VM1, add a dedicated release public key to the deployment account's authorized keys with prefix `restrict,command="/opt/smartbooking/bin/receive-release.sh"`. Use key-only authentication and restrict management reachability. Set environment variables `SMARTBOOKING_SSH_HOST` and `SMARTBOOKING_SSH_PORT`. Store `SMARTBOOKING_DEPLOY_KEY` and an out-of-band verified `SMARTBOOKING_KNOWN_HOSTS` as environment secrets. If GitHub-hosted runners cannot reach the approved management network, use the manual release path.

For an approved manual update, place the exact tested source under `releases/<commit-sha>` and run `flock -w 120 /opt/smartbooking/deploy.lock /opt/smartbooking/bin/activate-release.sh <commit-sha> --build` as the deploy user. Retain the prior images and source. Run a verified database backup before each schema change.

## 5. Verify and monitor

- Test `/api/health` and `/api/ready` via `http://127.0.0.1:8080` on VM1 and via the external HTTPS hostname. Exercise booking and staff login.
- Reach Kuma via `ssh -L 3001:127.0.0.1:3001 <admin>@<vm1-management-host>`. Create its first administrator. Add HTTP monitors for `http://web:8080/api/health`, `http://web:8080/api/ready` and the public HTTPS readiness endpoint.
- In an approved maintenance window reboot each VM and verify app, tunnel, database and monitor recovery. Confirm TCP 5432 is inaccessible from an unrelated machine. Run the restore and rollback drills and record their outcomes.

## Upgrading from v1.0 to v1.1

On VM2, take and verify a backup before activating the release. Rehearse restoring it into an isolated database. Release activation runs Alembic through the one-off migration container, then reapplies runtime grants and checks revision `0002`. The migration backfills previous staff and service pairs and preserves appointment and payment history. Review those pairs before accepting new bookings. Add qualifications for any new staff or services through the owner portal.

After rollout check an upcoming booking, the anonymous queue display, actual payments and expenses, staff access and the HTTPS readiness endpoint. If rollback requires the v1.0 schema, use the pre-upgrade backup and the approved recovery procedure, or deploy a compatible forward fix. Revision `0002` adds business records that a live downgrade would discard. Run `demo-v11` only on an initialized development demo business.

## Upgrading from v1.1 to v1.2

1. Schedule a write freeze. Take a fresh verified VM2 backup and rehearse restoring it into an isolated database. Record counts for businesses, reservations, queue tickets and payments.
2. Run release activation. The migration container upgrades to revision `0003` and reapplies runtime grants. Confirm that the release image becomes ready. Retain the prior image and dump together.
3. Compare data after activation. Exercise booking and private tracking, a staff queue call and start, and owner finance for a known date range. Review inherited real qualifications independently of the development seed.
4. Confirm cleanup, backup and monitoring timers, and follow the [rollback guide](ROLLBACK.md) if application and schema versions diverge.

## Free hosting and lab fallback

Ask the university for an existing domain delegation and two lab VMs. Eligible students can check current provider offers in the GitHub Student Developer Pack. Offer eligibility, included credit and renewal costs vary. Obtain approval before registering anything and use an existing delegated hostname where possible. Cloudflare can manage the DNS route and HTTPS for an authorized zone.

For a local demonstration, create two Ubuntu 24.04 guests in an existing hypervisor. Give each guest a stable address on an isolated host-only network, and allow VM2 traffic only from VM1. VM1 can use a separate outbound NIC for packages and the tunnel when authorized.

For a private two-VM lab without an HTTPS hostname, keep the VM2 address, separate runtime and migration users, and verified database TLS. In the lab copies of both VM1 environment files set `ENVIRONMENT=development` and `APP_ORIGIN=http://127.0.0.1:8080`. Build, migrate and initialize a lab business using the commands from section 3. Start only the application and monitoring services, and forward them from the operator's computer.

```sh
# VM1, after building and initializing the lab business
"${compose[@]}" up -d --wait api web kuma
# Operator's terminal
ssh -N -L 8080:127.0.0.1:8080 -L 3001:127.0.0.1:3001 operator@vm1-lab-address
```

Open [the local VM1 tunnel endpoint](http://127.0.0.1:8080/). This demonstrates container separation and PostgreSQL isolation. Public DNS, trusted edge HTTPS and named-tunnel reachability remain separate acceptance checks. A laptop must remain powered on and reachable for remote availability, and local electricity and internet are existing operating costs.

[GitHub Student Developer Pack](https://education.github.com/pack) · [PostgreSQL on Ubuntu](https://www.postgresql.org/download/linux/ubuntu/)

[Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/) · [Cloudflare named tunnel](https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/create-local-tunnel/) · [Uptime Kuma](https://github.com/louislam/uptime-kuma/wiki/)
