# SmartBooking v1.2

[Public website](https://smartbooking.dpdns.org/) · [Staff portal](https://smartbooking.dpdns.org/admin) · [Readiness](https://smartbooking.dpdns.org/api/ready)

[VirtualBox laboratory and diagram (AZ)](docs/VIRTUALBOX_AZ.md) · [University demonstration checklist (AZ)](docs/UNIVERSITY_LAB_CHECKLIST_AZ.md)

Bilingual appointment booking and live queue management for a single salon, barbershop or service business. Customers browse services, choose a qualified specialist and manage future appointments with a private tracking link. Staff run the queue and record completed payments. Owners manage staff accounts, expenses and financial reporting.

## Local quick start

Install Docker Engine or Docker Desktop with Compose. Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD` to a new random password, and keep `APP_ORIGIN` equal to the exact address you will open in the browser.

```sh
docker compose up --build -d
docker compose exec api python -m app.cli demo
docker compose exec api python -m app.cli demo-v11
docker compose exec api python -m app.cli demo-v12
```

Choose an owner password of at least 12 characters at the prompt. Open the [customer website](http://127.0.0.1:8080/), [booking wizard](http://127.0.0.1:8080/book), [staff portal](http://127.0.0.1:8080/admin) or [public queue display](http://127.0.0.1:8080/display). Sign in with `owner@example.test` and your chosen password. `demo-v11` adds labeled fictional records once per demo business. `demo-v12` fills missing information for known demonstration items and removes eligible legacy demo assignments. Existing owner passwords are preserved. Both commands require an active development or test demo tenant.

To initialize a real business on an empty database, use `docker compose exec api python -m app.cli init --name "Your shop" --email "owner@example.org"`. Create services and employees, assign their qualifications, then add working schedules. Operators can configure business hours independently from employee availability.

- [Local development and testing](docs/LOCAL_DEVELOPMENT.md)
- [Two-VM installation and deployment](docs/DEPLOYMENT.md)
- [Backup and restore](docs/OPERATIONS.md), [rollback](docs/ROLLBACK.md) and [security](docs/SECURITY.md)
- [Architecture](docs/ARCHITECTURE.md), [database](docs/DATABASE.md) and [API](docs/API.md)
- [Team workflow](docs/TEAM_WORKFLOW.md), [Azerbaijani presentation guide](docs/PRESENTATION_GUIDE_AZ.md) and [release checklist](docs/FINAL_CHECKLIST.md)
- [v1.2 audit](docs/V1_2_AUDIT.md), [changelog](CHANGELOG.md), [release status](PROJECT_STATUS.md) and [test results](TEST_RESULTS.md)
