# Architecture

```mermaid
flowchart LR
  Browser[Customer or staff browser] -->|DNS lookup| DNS["Cloudflare DNS · smartbooking.dpdns.org<br/>Proxied CNAME · b2e387ad-b151-4f4c-b721-ff575b226f57.cfargotunnel.com"]
  Browser -->|HTTPS TCP 443| Edge[Cloudflare edge]
  DNS -. Resolves booking hostname .-> Edge
  GitHub["GitHub · Efsann/SmartBooking"] -->|push to main| Actions["GitHub Actions CI · tests, AMD64, ARM64"]
  Actions -->|Verified commit| Operator["Windows operator · Vite assets and checksum"]
  subgraph VM1[VM1 Ubuntu 24.04 · 192.168.50.10]
    Deploy[Versioned release] -->|Docker Compose| Nginx
    Tunnel["smartbooking · cloudflared · 172.30.243.2"] -->|"http://web:8080"| Nginx["Nginx and React · 172.30.243.3"]
    Nginx -->|Private Docker bridge /api| API["FastAPI · api:8000"]
    Kuma["Uptime Kuma · 127.0.0.1:3001"] -->|Health and readiness| Nginx
    Kuma -->|Public readiness · HTTPS 443| Edge
  end
  subgraph VM2[VM2 Ubuntu 24.04 · 192.168.50.20]
    DB[(PostgreSQL 16)]
    Backup[systemd backup timer] --> DB
    Backup --> Store[Protected backups and checksums]
  end
  Edge <-->|Named Tunnel · outbound QUIC UDP 7844| Tunnel
  Operator -->|SSH and SCP · 2222 to 22| Deploy
  GitHub -->|git clone and fetch · HTTPS 443| Deploy
  API -->|Private VM network, TCP 5432, verify-full TLS| DB
```

The production web container publishes only to VM1 loopback on 8080. The connector reaches its Docker alias directly. The application database accepts TLS from VM1 only. SSH management uses Windows loopback ports 2222 and 2223 mapped to the guests' port 22. The [VirtualBox diagram](VIRTUALBOX_AZ.md) also shows the separate demonstration environment, private management ports and backup path. A push runs CI. Publishing a release is a separate operator action.

The web origin serves the built frontend and proxies same-origin API calls. One FastAPI service owns booking rules and state transitions. PostgreSQL is the source of truth for scheduling, sessions, privacy-preserving tracking and reporting. Queue and tracking views poll periodically. The queue uses staff actions for service start and completion. Availability uses a 15-minute start grid with each service's actual duration.

One configured tenant serves every MVP route. Business data carries a tenant ID and cross-table references pair that ID with the referenced record. The UI displays Asia/Baku, independently of browser and host timezones. The authenticated dashboard uses server-generated aggregates.

```mermaid
sequenceDiagram
  participant Customer
  participant API as FastAPI
  participant DB as PostgreSQL
  participant Staff
  Customer->>API: Select service, employee and time
  API->>DB: Lock employee, validate qualification, hours and capacity
  DB-->>API: Save appointment or reject overlapping reservation
  API-->>Customer: Return private tracking link
  Staff->>API: Dispatch next visit for this employee
  API->>DB: Lock employee and prioritize the due appointment
  API->>DB: Otherwise call or start the oldest qualified walk-in that fits
  Staff->>API: Start the called ticket within the five-minute hold
  Customer->>API: Poll tracking with the private token
  API-->>Customer: Return status and estimated wait
```

Service categories and the specialist-to-service relationship are scoped by the business. Appointment availability, public and staff bookings, rescheduling, queue estimates and dispatch all check qualifications. Migration `0002` backfills the v1.0 all-services policy for existing staff and services. Changing qualifications cannot invalidate an open reservation or serving walk-in. Breaks are gaps between working shifts.

The booking wizard and office interfaces use the same API and conflict checks. The anonymous queue screen polls for ticket numbers and public staff availability. The private tracker uses the existing token digest and updates upcoming appointments only. The finance API aggregates actual payments by receipt date, forecasts by appointment date, and expenses by incurred date. Notification delivery status is persisted separately from the booking so an optional Telegram failure leaves the visit recorded.

The target uses two existing, privately networked virtual machines and an existing Cloudflare-managed domain or delegated hostname. Using those resources can keep incremental infrastructure spend at 0 AZN. Availability of those resources is an operator prerequisite.

The dashboard separates staff operations from owner finance. Operational data refreshes every 15 seconds. Owner charts use Baku dates and the same SQL totals as Finance. PostgreSQL stores optional employee profile images with a 200 KiB bound and composite ownership. The application serves those images directly, so no object-storage account is required.
