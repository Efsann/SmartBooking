# SmartBooking — Online Reservation & Live Queue Management System

<p align="center">
  <img src="https://img.shields.io/badge/Project-SmartBooking-087f5b?style=for-the-badge" alt="SmartBooking"/>
  <img src="https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-61dafb?style=for-the-badge" alt="React"/>
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Database-PostgreSQL%2016-336791?style=for-the-badge" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Infrastructure-Docker-2496ED?style=for-the-badge" alt="Docker"/>
</p>

<p align="center">
  <b>Professional Appointment Booking, Electronic Queue and Business Management Platform</b>
</p>

<p align="center">
  <a href="https://smartbooking.dpdns.org/">Live Website</a> •
  <a href="https://smartbooking.dpdns.org/book">Book an Appointment</a> •
  <a href="https://smartbooking.dpdns.org/queue">Live Queue</a> •
  <a href="https://smartbooking.dpdns.org/admin">Admin Panel</a> •
  <a href="https://github.com/Efsann/SmartBooking/actions">GitHub Actions</a>
</p>

---

## 📌 About the Project

**SmartBooking** is a modern web-based appointment reservation, electronic queue and business management platform developed for salons, barbershops and service-oriented businesses.

The platform allows customers to browse services, select qualified specialists, check available appointment times, create reservations and track their bookings.

Business owners and staff can manage appointments, employees, services, working schedules, walk-in customers, electronic queues, payments, expenses and business performance through a centralized administration dashboard.

SmartBooking combines modern frontend technologies, a Python backend, PostgreSQL database infrastructure and containerized deployment across two separate Ubuntu virtual machines.

The project was developed as a three-student university DevOps group project, with a focus on practical software deployment, infrastructure management, database security, automated testing and monitoring.

### 🌐 Live Application

| Application | URL |
|---|---|
| Main Website | https://smartbooking.dpdns.org |
| Admin Dashboard | https://smartbooking.dpdns.org/admin |
| Appointment Booking | https://smartbooking.dpdns.org/book |
| Live Queue | https://smartbooking.dpdns.org/queue |
| Public Queue Display | https://smartbooking.dpdns.org/display |
| API Health | https://smartbooking.dpdns.org/api/health |
| API Readiness | https://smartbooking.dpdns.org/api/ready |
| GitHub Repository | https://github.com/Efsann/SmartBooking |

---

## ✨ Main Features

### 1. Customer Reservation System

Customers can:
- Browse available services and categories.
- View service descriptions and prices.
- Browse specialists and their qualifications.
- Select a preferred employee.
- Check available reservation slots.
- Book appointments online.
- Receive a private reservation tracking link.
- Track existing reservations.
- Reschedule or cancel eligible appointments.

The system checks employee qualifications, working hours, existing reservations and schedule conflicts before accepting a booking.

### 2. Electronic Live Queue

SmartBooking also supports customers who visit without an appointment.

Features include:
- Walk-in queue registration.
- Automatic queue ticket generation.
- Unique ticket numbers.
- Queue position tracking.
- Estimated waiting time.
- Public queue display.
- Employee availability monitoring.
- Calling and dispatching customers.
- Queue cancellation and ticket management.

Scheduled appointments are prioritized when the queue system determines which customer can be served.

### 3. Employee Management

Administrators can:
- Add and edit employees.
- Assign services to qualified specialists.
- Configure weekly working schedules.
- Manage employee availability.
- View employee performance.
- Add employee profile photos.
- Manage bilingual employee descriptions.

### 4. Service Management

The platform supports:
- Service creation and editing.
- Service categories.
- Azerbaijani and English service descriptions.
- Individual service durations.
- Service prices.
- Employee-service qualification assignments.
- Service activation and deactivation.

The current demonstration catalog includes eight active services and five fictional specialists.

### 5. Financial Management

The administration dashboard includes:
- Actual collected revenue.
- Projected appointment revenue.
- Payment records.
- Cash and card payment methods.
- Expense management.
- Expense categories.
- Net profit calculations.
- Revenue by employee.
- Revenue by service.
- Daily, weekly and monthly reports.
- CSV report exports.

Actual revenue is based on recorded payments. Projected revenue is calculated separately from eligible future appointments.

All financial calculations use integer qəpik values to avoid floating-point precision problems.

### 6. Administration Dashboard

The dashboard provides:
- Reservation statistics.
- Upcoming appointments.
- Employee availability.
- Live queue information.
- Revenue and expense indicators.
- Business performance charts.
- Date filters.
- Operational management tools.

### 7. Localization and User Experience

- Azerbaijani language.
- English language.
- Dark theme.
- Light theme.
- Responsive desktop interface.
- Tablet and mobile compatibility.
- Localized dates and currency.
- Asia/Baku timezone support.

---

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Frontend | React 19 | User interface |
| Programming Language | TypeScript | Type-safe frontend development |
| Build Tool | Vite | Frontend development and production builds |
| Styling | Tailwind CSS | Responsive interface |
| Charts | Recharts | Business analytics |
| Localization | i18next | Azerbaijani and English |
| Backend | Python FastAPI | REST API and business logic |
| Database Access | SQLAlchemy | Database connectivity |
| Database Driver | Psycopg 3 | PostgreSQL connectivity |
| Database | PostgreSQL 16 | Persistent data storage |
| Database Migrations | Alembic | Schema version management |
| Web Server | Nginx | Static hosting and reverse proxy |
| Containers | Docker | Application containerization |
| Container Management | Docker Compose | Multi-container orchestration |
| Public Access | Cloudflare Tunnel | Secure external access |
| DNS and HTTPS | Cloudflare | Domain and traffic management |
| CI | GitHub Actions | Automated validation |
| Monitoring | Uptime Kuma | Service availability |
| Testing | Pytest | Backend testing |
| Frontend Testing | Vitest | Unit testing |
| Browser Testing | Playwright | End-to-end testing |
| Operating System | Ubuntu 24.04 LTS | Server infrastructure |

---

## 🏗️ System Architecture

SmartBooking uses a two-virtual-machine architecture.

Frontend and backend services run on the first Ubuntu virtual machine, while PostgreSQL runs independently on the second Ubuntu virtual machine.

This separation improves database isolation, access control and infrastructure organization.

### Architecture Diagram

```mermaid
flowchart TB
    USER["Customer / Staff / Admin"]
    BROWSER["Web Browser"]

    USER --> BROWSER

    subgraph INTERNET["Public Internet"]
        DNS["Cloudflare DNS<br/>smartbooking.dpdns.org"]
        EDGE["Cloudflare Edge<br/>HTTPS / TLS"]
        TUNNEL["Cloudflare Named Tunnel"]
    end

    BROWSER --> DNS
    DNS --> EDGE
    EDGE <--> TUNNEL

    subgraph HOST["Windows Host · VirtualBox"]
        
        subgraph VM1["VM1 · Application Server<br/>Ubuntu 24.04.5<br/>192.168.50.10"]

            subgraph DOCKER["Docker Compose"]
                CF["cloudflared"]
                NGINX["Nginx + React<br/>Frontend"]
                API["FastAPI<br/>Backend"]
                KUMA["Uptime Kuma<br/>Monitoring"]
            end

        end

        subgraph VM2["VM2 · Database Server<br/>Ubuntu 24.04.5<br/>192.168.50.20"]
            PG[("PostgreSQL 16.16")]
            BACKUP["Automated Backup<br/>pg_dump + SHA-256"]
        end

        VM1 <-->|"Private Network<br/>TLS 1.3 · TCP 5432"| VM2
    end

    TUNNEL <--> CF
    CF --> NGINX
    NGINX --> API
    API --> PG
    KUMA --> NGINX
    PG --> BACKUP

    GH["GitHub Repository"]
    CI["GitHub Actions<br/>Tests and Docker Builds"]

    GH --> CI
    CI -.->|"Verified source / controlled release"| VM1
```

### Infrastructure Configuration

| Parameter | VM1 | VM2 |
|---|---|---|
| VirtualBox Name | devops-vm | smartbooking-db |
| Hostname | smartbooking-app | smartbooking-db |
| Operating System | Ubuntu 24.04.5 LTS | Ubuntu 24.04.5 LTS |
| RAM | 4 GB | 2 GB |
| CPU | 2 vCPU | 1 vCPU |
| Private IP | 192.168.50.10 | 192.168.50.20 |
| Main Services | Docker, Nginx, FastAPI, React, cloudflared, Uptime Kuma | PostgreSQL 16.16, backup |
| Main Port | Internal application services | TCP 5432 |

Both virtual machines operate on the same private VirtualBox network.

Each VM also has a NAT adapter for outbound internet access.

### Network and Port Architecture

| Port | Service | Access |
|---|---|---|
| 443 | HTTPS | Public through Cloudflare |
| 7844/UDP | Cloudflare Tunnel QUIC | Outbound connection |
| 8080 | Nginx / Frontend | VM1 loopback and internal Docker network |
| 8000 | FastAPI | Internal Docker network |
| 5432 | PostgreSQL | Private VM network, VM1 only |
| 3001 | Uptime Kuma | VM1 loopback |
| 22 | SSH | Host-loopback forwarding for administration |

SSH management forwarding uses Windows localhost ports 2222 and 2223.

PostgreSQL is not exposed to the public internet.

---

## 🔄 How SmartBooking Works

### Customer Request Flow

```mermaid
sequenceDiagram
    actor Customer
    participant Browser
    participant CF as Cloudflare
    participant Nginx
    participant API as FastAPI
    participant DB as PostgreSQL

    Customer->>Browser: Opens SmartBooking
    Browser->>CF: HTTPS Request
    CF->>Nginx: Secure Tunnel
    Nginx-->>Browser: React Application

    Customer->>Browser: Selects Service and Time
    Browser->>API: POST /api/bookings
    API->>DB: Validate Availability
    DB-->>API: Availability Result

    API->>DB: Insert Reservation
    DB-->>API: Saved Reservation

    API-->>Browser: JSON Response
    Browser-->>Customer: Booking Confirmation
```

### Request and Response

The frontend communicates with FastAPI through REST API endpoints.

Example readiness request:

```http
GET /api/ready
```

Successful response:

```http
HTTP/1.1 200 OK
Content-Type: application/json
```

```json
{
  "status": "ready"
}
```

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Application health |
| GET | `/api/ready` | Database and migration readiness |
| GET | `/api/catalog` | Services and specialists |
| GET | `/api/availability` | Available reservation times |
| POST | `/api/bookings` | Create appointment |
| GET | `/api/queue` | Queue information |
| POST | `/api/queue` | Register walk-in customer |
| GET | `/api/queue/board` | Public queue display |
| POST | `/api/track` | Track reservation or queue ticket |
| POST | `/api/auth/login` | Administrator login |
| POST | `/api/auth/logout` | Administrator logout |

Authenticated administrative endpoints are available under `/api/admin`.

The full API description is available in [docs/API.md](docs/API.md).

Interactive Swagger documentation is available in development mode at `/api/docs`. Production disables the interactive API documentation routes.

---

## 🗄️ Database Architecture

SmartBooking uses PostgreSQL 16.16 as its primary relational database.

The database is installed on VM2:

```text
VM2: 192.168.50.20
Database: smartbooking
Port: 5432
```

### Main Database Entities

| Entity | Description |
|---|---|
| BUSINESS | Business configuration |
| EMPLOYEE | Employee information |
| SERVICE | Available services |
| CUSTOMER | Customer records |
| RESERVATION | Appointment records |
| QUEUE_TICKET | Walk-in queue tickets |
| PAYMENT | Recorded payments |
| WORK_SHIFT | Employee schedules |
| EMPLOYEE_SERVICE | Employee qualifications |
| EXPENSE | Business expenses |
| EXPENSE_CATEGORY | Expense categories |
| ADMIN_USER | Administrator accounts |
| ADMIN_SESSION | Authentication sessions |
| AUDIT_EVENT | Administrative activity |
| NOTIFICATION_EVENT | Notification delivery records |

### Database Relationships

```mermaid
erDiagram
    BUSINESS ||--o{ EMPLOYEE : employs
    BUSINESS ||--o{ SERVICE : offers
    BUSINESS ||--o{ CUSTOMER : serves
    BUSINESS ||--o{ RESERVATION : owns

    EMPLOYEE ||--o{ WORK_SHIFT : has
    EMPLOYEE ||--o{ EMPLOYEE_SERVICE : qualifies
    SERVICE ||--o{ EMPLOYEE_SERVICE : assigned

    EMPLOYEE ||--o{ RESERVATION : handles
    SERVICE ||--o{ RESERVATION : selected
    CUSTOMER ||--o{ RESERVATION : creates

    CUSTOMER ||--o{ QUEUE_TICKET : joins
    SERVICE ||--o{ QUEUE_TICKET : requests

    RESERVATION ||--o| PAYMENT : receives
    QUEUE_TICKET ||--o| PAYMENT : receives

    BUSINESS ||--o{ EXPENSE : records
    BUSINESS ||--o{ AUDIT_EVENT : logs
```

The schema is managed through Alembic migrations.

Current migration revisions:

- `0001_initial`
- `0002_product_upgrade`
- `0003_final_release`

Important database mechanisms include:
- Primary keys and foreign keys.
- Business-scoped data relationships.
- Reservation conflict constraints.
- Employee-service qualification validation.
- Transaction locking.
- Unique payment constraints.
- Indexed queries.
- Secure database roles.

The application uses separate migration-owner and runtime database permissions.

### PostgreSQL Security

Production database connectivity uses:

- Private IPv4 networking.
- PostgreSQL TLS encryption.
- Certificate hostname verification.
- Firewall restrictions.
- Least-privilege database accounts.
- Restricted access to port 5432.

VM1 connects to VM2 over the private network using TLS 1.3.

---

## 🐳 Docker Architecture

Docker packages application components into independent containers.

### Frontend Dockerfile

Location:

```text
frontend/Dockerfile
```

Responsibilities:
- Install frontend dependencies.
- Compile the React and TypeScript application.
- Generate optimized production assets.
- Serve application files through Nginx.

### Backend Dockerfile

Location:

```text
backend/Dockerfile
```

Responsibilities:
- Prepare the Python runtime.
- Install backend dependencies.
- Configure the FastAPI application.
- Start the application through Uvicorn.

### Docker Compose Files

| File | Purpose |
|---|---|
| `compose.yaml` | Local development |
| `compose.production.yaml` | Production deployment |
| `infra/vm1/compose.public.yaml` | Public ingress configuration |

Production containers use restart policies, health checks, read-only filesystems where configured, restricted capabilities and rotating logs.

### Useful Docker Commands

```bash
docker ps
```

Show running containers.

```bash
docker ps -a
```

Show all containers.

```bash
docker images
```

Show available images.

```bash
docker compose ps
```

Show Compose service status.

```bash
docker stats --no-stream
```

Display container resource consumption.

```bash
docker logs smartbooking-api-1
```

Display backend logs.

---

## ☁️ Cloudflare, DNS and HTTPS

SmartBooking uses the following public hostname:

**https://smartbooking.dpdns.org**

DNS is managed through Cloudflare.

The domain uses Cloudflare nameservers and a proxied CNAME record pointing to the Named Tunnel.

### Request Flow

1. The user opens the website.
2. DNS resolves the domain through Cloudflare.
3. The browser establishes an HTTPS connection to Cloudflare.
4. Cloudflare routes the request through the named tunnel.
5. The `cloudflared` connector forwards the request to Nginx.
6. Nginx serves React files or proxies API requests to FastAPI.

### Cloudflare Tunnel Benefits

- No public PostgreSQL port.
- No public SSH exposure.
- No need for a dedicated public server IP.
- Encrypted connection from the server to Cloudflare.
- Public HTTPS access.
- No inbound application port forwarding required.

The Windows host, both VMs and internet connection must remain active for the locally hosted application to remain publicly available.

---

## 🔁 GitHub Actions and CI/CD

The project uses GitHub for source control and GitHub Actions for automated validation.

Repository:

https://github.com/Efsann/SmartBooking

CI checks include:

- Backend test execution.
- Frontend unit tests.
- TypeScript validation.
- Production frontend build.
- Playwright browser tests.
- AMD64 Docker image build.
- ARM64 Docker image build.

### CI Workflow

```mermaid
flowchart TD
    A["Developer changes code"] --> B["Git Commit"]
    B --> C["Git Push / Pull Request"]
    C --> D["GitHub Actions"]
    D --> E["Backend Tests"]
    D --> F["Frontend Tests"]
    D --> G["Production Build"]
    D --> H["Docker AMD64"]
    D --> I["Docker ARM64"]

    E --> J{"All Checks Passed?"}
    F --> J
    G --> J
    H --> J
    I --> J

    J -->|Yes| K["Ready for Review / Merge"]
    J -->|No| L["Fix the Issue"]
    L --> B
```

CI automatically validates code changes.

Production release activation is a separate controlled deployment operation. The existence of a deployment workflow does not mean every Git push automatically deploys to production.

---

## 📊 Monitoring and Health Checks

SmartBooking uses Uptime Kuma to monitor service availability.

Important endpoints:

```text
/api/health
/api/ready
https://smartbooking.dpdns.org/api/ready
```

The health endpoint checks application liveness.

The readiness endpoint verifies that the application can access the expected database schema and active business configuration.

### Useful Server Monitoring Commands

```bash
hostname
```

Display server hostname.

```bash
ip -br a
```

Display network interfaces and addresses.

```bash
free -h
```

Display RAM usage.

```bash
df -h
```

Display disk usage.

```bash
uptime
```

Display server uptime and load averages.

```bash
docker ps
```

Display running Docker containers.

---

## 💾 Backup and Recovery

Database backups are configured on VM2.

The backup system uses:
- PostgreSQL `pg_dump`.
- SHA-256 checksum verification.
- Scheduled systemd timer.
- Protected backup directories.
- Fourteen-day local retention.

The scheduled backup time is 02:30 Asia/Baku.

Backup files are stored separately from application source code and GitHub releases.

A restore test has been performed into a separate recovery database.

**Disaster recovery consideration:** Local backups on VM2 do not protect against physical loss of the VM2 disk. An additional encrypted off-VM backup copy is recommended.

More details: [docs/OPERATIONS.md](docs/OPERATIONS.md).

---

## 🔐 Security

Security is an important part of the SmartBooking architecture.

Implemented controls include:

- Argon2id password hashing.
- Secure administrator sessions.
- Secure, HttpOnly and SameSite cookies in production.
- Origin validation for unsafe requests.
- API rate limiting.
- Input validation.
- Tenant-scoped database queries.
- Restricted PostgreSQL network access.
- TLS certificate verification.
- Private customer tracking tokens.
- Parameterized SQL queries.
- Docker container hardening.
- Rotating application logs.
- No production credentials in Git.

Production secrets and private configuration are stored outside the Git repository.

Never commit `.env` files, database passwords, tunnel credentials, SSH private keys or database backup files.

See [docs/SECURITY.md](docs/SECURITY.md).

---

## 🚀 Getting Started — Local Development

### Prerequisites

Install:

- Git.
- Node.js 24.
- Python 3.11–3.13.
- Docker Engine or Docker Desktop.
- Docker Compose.

PostgreSQL 16 is recommended.

### 1. Clone the Repository

```bash
git clone https://github.com/Efsann/SmartBooking.git
cd SmartBooking
```

### 2. Configure Environment

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Set a strong random `POSTGRES_PASSWORD` in `.env`.

Make sure `APP_ORIGIN` matches the exact browser address you intend to use.

Never publish the completed `.env` file.

### 3. Start the Application

```bash
docker compose up --build -d
```

### 4. Initialize Development Demo Data

Run these commands only against an isolated development or test database:

```bash
docker compose exec api python -m app.cli demo
```

```bash
docker compose exec api python -m app.cli demo-v11
```

```bash
docker compose exec api python -m app.cli demo-v12
```

Choose an administrator password of at least 12 characters when prompted.

These seed commands are intended for development and test environments, not production.

### 5. Open the Local Application

| Page | Local URL |
|---|---|
| Main Website | http://127.0.0.1:8080 |
| Booking | http://127.0.0.1:8080/book |
| Admin | http://127.0.0.1:8080/admin |
| Public Queue | http://127.0.0.1:8080/queue |
| Queue Display | http://127.0.0.1:8080/display |

Local development credentials:

```text
Email: owner@example.test
Password: The password selected during initialization
```

### Initialize a New Business

For a new empty local database:

```bash
docker compose exec api python -m app.cli init \
  --name "Your Business" \
  --email "owner@example.org"
```

Then configure services, employee qualifications and working schedules.

---

## 🧪 Testing

SmartBooking includes backend, frontend and browser-based automated tests.

### Backend Tests

From the `backend` directory:

```bash
python -m pytest -q
```

The test environment requires a disposable PostgreSQL database and the `btree_gist` extension.

### Frontend Unit Tests

From the `frontend` directory:

```bash
npm ci
npm test
```

### TypeScript and Production Build

```bash
npm run build
```

### Playwright End-to-End Tests

```bash
npx playwright install chromium
npm run test:e2e
```

Browser tests can create and modify records. Always use a disposable database or isolated test tenant rather than production customer data.

Test evidence and the latest recorded results are maintained in [TEST_RESULTS.md](TEST_RESULTS.md).

---

## 👥 Development Team

SmartBooking was developed as a three-student DevOps university project.

| Team Member | Responsibility |
|---|---|
| **Efşan Sətiyev** | Team Lead, Full-Stack Development, Docker, Application Integration, Cloudflare and DNS |
| **Aqşin Ələkbərov** | Database Engineering, PostgreSQL, SQL Reporting, Database Documentation and Backup |
| **Abbas Əbusəttarov** | Monitoring, Quality Assurance, Availability Checks and Infrastructure Documentation |

The team collaborates through a shared GitHub repository, independent feature branches, commits and Pull Requests.

### Git Workflow

```bash
git clone https://github.com/Efsann/SmartBooking.git
cd SmartBooking

git switch main
git pull --ff-only origin main

git switch -c feature/your-feature
```

After completing a change:

```bash
git status
git diff
git add .
git diff --cached
git commit -m "Describe the actual change"
git push -u origin HEAD
```

Create a Pull Request targeting `main` and wait for the required checks and review.

Each student should use their own GitHub account and commit only their actual contributions.

---

## 📁 Project Structure

```text
SmartBooking/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
│
├── backend/
│   ├── app/
│   │   ├── auth.py
│   │   ├── booking_changes.py
│   │   ├── catalog_admin.py
│   │   ├── finance.py
│   │   ├── main.py
│   │   ├── operations.py
│   │   ├── public.py
│   │   ├── queue.py
│   │   ├── reports.py
│   │   ├── scheduling.py
│   │   └── workspace.py
│   │
│   ├── migrations/
│   │   └── versions/
│   │
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── alembic.ini
│
├── frontend/
│   ├── src/
│   ├── e2e/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
│
├── infra/
│   ├── vm1/
│   ├── vm2/
│   └── windows/
│
├── docs/
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── DEPLOYMENT.md
│   ├── OPERATIONS.md
│   ├── SECURITY.md
│   ├── TEAM_WORKFLOW.md
│   ├── VIRTUALBOX_AZ.md
│   └── UNIVERSITY_LAB_CHECKLIST_AZ.md
│
├── compose.yaml
├── compose.production.yaml
├── README.md
├── CHANGELOG.md
├── PROJECT_STATUS.md
└── TEST_RESULTS.md
```

---

## 📚 Documentation

Detailed project documentation:

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System architecture and request flow |
| [Deployment](docs/DEPLOYMENT.md) | Two-VM production deployment |
| [VirtualBox Guide — AZ](docs/VIRTUALBOX_AZ.md) | Virtual machine setup and Azerbaijani commands |
| [Database](docs/DATABASE.md) | PostgreSQL schema and migration design |
| [Database ERD](docs/DATABASE_ERD.md) | Entity relationship diagram |
| [API Specification](docs/API.md) | API endpoints and contracts |
| [Local Development](docs/LOCAL_DEVELOPMENT.md) | Developer setup and tests |
| [Operations](docs/OPERATIONS.md) | Backup, restore and service management |
| [Security](docs/SECURITY.md) | Security and privacy controls |
| [Rollback](docs/ROLLBACK.md) | Application recovery procedure |
| [Team Workflow](docs/TEAM_WORKFLOW.md) | Three-student Git collaboration |
| [Docker and CI](docs/DOCKER_CI_AZ.md) | Docker and GitHub Actions explanation |
| [Monitoring](docs/MONITORING_AZ.md) | Uptime Kuma and monitoring |
| [QA Report](docs/QA_REPORT_AZ.md) | Quality assurance evidence |
| [University Checklist](docs/UNIVERSITY_LAB_CHECKLIST_AZ.md) | University requirements and demonstration evidence |
| [Presentation Guide](docs/PRESENTATION_GUIDE_AZ.md) | Azerbaijani presentation preparation |
| [Test Results](TEST_RESULTS.md) | Recorded test evidence |

---

## 🎓 University Project Context

**University:** Baku Engineering University  
**Course:** DevOps  
**Project:** SmartBooking — Online Reservation and Electronic Queue Management System

### Main DevOps Learning Objectives

This project demonstrates practical implementation of:

1. Linux server administration.
2. Virtual machine management.
3. Network configuration and private communication.
4. Docker containerization.
5. Docker Compose orchestration.
6. Frontend and backend deployment.
7. PostgreSQL database administration.
8. Secure database connectivity.
9. Nginx reverse proxy configuration.
10. Cloudflare DNS and HTTPS.
11. Cloudflare Tunnel.
12. Git and GitHub collaboration.
13. Automated testing through GitHub Actions.
14. Backup and recovery.
15. Application monitoring and health checks.

The project uses existing local infrastructure and free software. The VirtualBox environment is hosted on a Windows computer, so the host computer, both Ubuntu VMs and internet connection must remain available for the public application to stay online.

---

## 📌 Project Status

SmartBooking v1.2 has been deployed to the two-VM VirtualBox environment and exposed through Cloudflare Named Tunnel.

The application, database, public HTTPS access, monitoring and reboot recovery have been tested according to the recorded verification reports.

Some release and operational activities remain operator-controlled rather than automatically executed on every Git push.

For the latest verified state, see:

- [Project Status](PROJECT_STATUS.md)
- [Test Results](TEST_RESULTS.md)
- [Final Checklist](docs/FINAL_CHECKLIST.md)

---

## 📜 License

This repository is a university group project.

No open-source license is currently declared. Reuse, redistribution and commercial use should not be assumed to be permitted without authorization from the project contributors.

---

<p align="center">
  <b>SmartBooking — Making Reservations and Customer Queue Management Smarter.</b>
  <br/>
  Built with React, FastAPI, PostgreSQL and Docker.
</p>
