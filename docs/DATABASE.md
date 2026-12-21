# Database and migration plan

Revision `0002` adds `service_category`, `employee_service`, `expense_category`, `expense` and `notification_event`, along with business contact fields, public opening hours and bilingual descriptions. Composite foreign keys reject cross-business assignments. Existing reservations, prices, administrator accounts and payments are preserved. New employees need explicit qualifications.

An expense uses a Baku business date and an integer amount in qəpik. Net profit is actual recorded payments minus expenses incurred in the selected period. Open, unelapsed appointments contribute projected revenue independently. Actual payment breakdowns use the original reservation or walk-in link. The demo fixture gate prevents re-inserting an already-seeded sample dataset.

```mermaid
erDiagram
  BUSINESS ||--o{ EMPLOYEE : employs
  BUSINESS ||--o{ SERVICE : offers
  BUSINESS ||--o{ CUSTOMER : serves
  BUSINESS ||--o{ QUEUE_COUNTER : numbers
  BUSINESS ||--o{ SERVICE_CATEGORY : groups
  SERVICE_CATEGORY o|--o{ SERVICE : categorizes
  EMPLOYEE ||--o{ EMPLOYEE_SERVICE : qualifies
  SERVICE ||--o{ EMPLOYEE_SERVICE : requires
  EMPLOYEE ||--o| EMPLOYEE_PHOTO : displays
  EMPLOYEE ||--o{ WORK_SHIFT : has
  EMPLOYEE ||--o{ RESERVATION : reserves
  SERVICE ||--o{ RESERVATION : prices
  CUSTOMER ||--o{ RESERVATION : books
  CUSTOMER ||--o{ QUEUE_TICKET : joins
  SERVICE ||--o{ QUEUE_TICKET : requests
  EMPLOYEE o|--o{ QUEUE_TICKET : serves
  RESERVATION ||--o| PAYMENT : receives
  QUEUE_TICKET ||--o| PAYMENT : receives
  BUSINESS ||--o{ AUDIT_EVENT : records
  BUSINESS ||--o{ EXPENSE_CATEGORY : defines
  EXPENSE_CATEGORY ||--o{ EXPENSE : groups
  BUSINESS ||--o{ NOTIFICATION_EVENT : records
  BUSINESS ||--o{ DEMO_SEED_VERSION : tracks
  BUSINESS ||--o{ ADMIN_USER : authorizes
  ADMIN_USER ||--o{ ADMIN_SESSION : owns
```

Reservations cover appointments and employee schedule blocks. A partial GiST exclusion constraint on business, employee and half-open timestamp range rejects overlapping pending, confirmed, serving and blocked reservations. Adjacent reservations are valid. Work shifts contain local minutes and weekday. Overnight work splits into two weekday rows, and individual appointments fit within one business date. A business-scoped day counter generates unique printable ticket codes. Random tracking and session tokens are hashed before storage.

The booking transaction locks the employee row before checking hours and inserting. This coordinates writes with changes to the roster, shifts, blackouts and active queue service. PostgreSQL still rejects conflicts if a writer bypasses API-level validation. The shift table has its own exclusion constraint to reject overlapping work intervals. A completed visit can have one actual payment. Scheduled prices are snapshots in qəpik. The forecast sums open appointment price snapshots, and actual revenue sums payments by recorded date.

The first Alembic revision creates the schema and requires the trusted `btree_gist` extension. The deployment owner creates that extension and retains schema ownership. The runtime account receives only the permissions needed for application data. Apply migrations before starting the new API and use additive migrations for normal releases. Prefer a forward fix after an incompatible migration. The restore drill uses a separate database and a verified backup.

Revision `0003` adds an optional Azerbaijani employee title and an optional, size-bounded photo linked by the tenant and employee keys. It extends queue states with `called` and `skipped`. A five-minute call hold reserves the employee's projected queue time, and partial unique indexes limit active tickets per employee and customer. No prior appointment or payment needs rewriting for this upgrade. Downgrading drops profile images and translates new queue states, so use the recovery runbook before attempting a schema reversal.

The explicit development-only `demo-v12` command targets recognizable legacy seed entries. It preserves current prices, custom descriptions and qualifications needed by active work. An owner can review inherited qualification pairs from `0002` using Employees. Real businesses have no automatic catalog rewrite.
