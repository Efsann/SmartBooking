# SmartBooking өгөгдлийн сангийн ER диаграм

Диаграм Alembic `0001_initial.py`, `0002_product_upgrade.py`, `0003_final_release.py`-ийн foreign key болон uniqueness дүрэмд тулгуурлав. Бүх холбоо `business_id`-ээр tenant-scoped; composite foreign key-үүд тухайн мөрүүд нэг бизнест харьяалагдахыг батална. `1` тал нь нэгийг, `o{` тал нь тэг эсвэл олон мөрийг, `o|` нь optional нэгийг илэрхийлнэ.

```mermaid
erDiagram
    BUSINESS {
        uuid id PK
        text slug UK
        text name
        boolean active
        jsonb opening_hours
    }
    ADMIN_USER {
        uuid id PK
        uuid business_id FK
        text email
        text role
        text password_hash
        boolean active
    }
    ADMIN_SESSION {
        text token_hash PK
        uuid business_id FK
        uuid user_id FK
        timestamptz expires_at
    }
    RATE_BUCKET {
        text scope PK
        text principal PK
        bigint bucket PK
        integer hits
    }
    EMPLOYEE {
        uuid id PK
        uuid business_id FK
        text name
        text title_az
        boolean active
    }
    EMPLOYEE_PHOTO {
        uuid business_id PK, FK
        uuid employee_id PK, FK
        text media_type
        bytea content
    }
    SERVICE_CATEGORY {
        uuid id PK
        uuid business_id FK
        text slug
        text name_az
    }
    SERVICE {
        uuid id PK
        uuid business_id FK
        uuid category_id FK
        text name_az
        integer duration
        integer price_qepik
        boolean active
    }
    EMPLOYEE_SERVICE {
        uuid business_id PK, FK
        uuid employee_id PK, FK
        uuid service_id PK, FK
    }
    WORK_SHIFT {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        integer weekday
        integer starts_minute
        integer ends_minute
    }
    CUSTOMER {
        uuid id PK
        uuid business_id FK
        text name
        text phone
        timestamptz created_at
    }
    RESERVATION {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        uuid customer_id FK
        uuid service_id FK
        text kind
        text status
        timestamptz starts_at
        timestamptz ends_at
        integer price_qepik
    }
    QUEUE_COUNTER {
        uuid business_id PK, FK
        date day PK
        integer last_number
    }
    QUEUE_TICKET {
        uuid id PK
        uuid business_id FK
        uuid customer_id FK
        uuid service_id FK
        uuid employee_id FK
        date day
        integer number
        text status
        integer price_qepik
    }
    PAYMENT {
        uuid id PK
        uuid business_id FK
        uuid reservation_id FK
        uuid ticket_id FK
        uuid recorded_by FK
        integer amount_qepik
        text method
        timestamptz paid_at
    }
    AUDIT_EVENT {
        bigint id PK
        uuid business_id FK
        uuid actor_id FK
        text action
        text entity
        timestamptz happened_at
    }
    EXPENSE_CATEGORY {
        uuid id PK
        uuid business_id FK
        text name
    }
    EXPENSE {
        uuid id PK
        uuid business_id FK
        uuid category_id FK
        date day
        integer amount_qepik
    }
    NOTIFICATION_EVENT {
        uuid id PK
        uuid business_id FK
        text kind
        text status
        timestamptz created_at
    }
    DEMO_SEED_VERSION {
        uuid business_id PK, FK
        text version PK
    }

    BUSINESS ||--o{ ADMIN_USER : owns
    ADMIN_USER ||--o{ ADMIN_SESSION : has
    BUSINESS ||--o{ EMPLOYEE : employs
    EMPLOYEE ||--o| EMPLOYEE_PHOTO : optionally_has
    BUSINESS ||--o{ SERVICE_CATEGORY : defines
    SERVICE_CATEGORY o|--o{ SERVICE : categorizes
    BUSINESS ||--o{ SERVICE : offers
    EMPLOYEE ||--o{ EMPLOYEE_SERVICE : qualified_by
    SERVICE ||--o{ EMPLOYEE_SERVICE : assigned_to
    EMPLOYEE ||--o{ WORK_SHIFT : works
    BUSINESS ||--o{ CUSTOMER : serves
    EMPLOYEE ||--o{ RESERVATION : assigned_to
    CUSTOMER ||--o{ RESERVATION : books
    SERVICE ||--o{ RESERVATION : selects
    BUSINESS ||--o{ QUEUE_COUNTER : numbers
    CUSTOMER ||--o{ QUEUE_TICKET : joins
    SERVICE ||--o{ QUEUE_TICKET : requests
    EMPLOYEE o|--o{ QUEUE_TICKET : serves
    RESERVATION o|--o| PAYMENT : may_receive
    QUEUE_TICKET o|--o| PAYMENT : may_receive
    ADMIN_USER ||--o{ PAYMENT : records
    BUSINESS ||--o{ AUDIT_EVENT : records
    ADMIN_USER o|--o{ AUDIT_EVENT : acts_in
    BUSINESS ||--o{ EXPENSE_CATEGORY : defines
    EXPENSE_CATEGORY ||--o{ EXPENSE : groups
    BUSINESS ||--o{ NOTIFICATION_EVENT : records
    BUSINESS ||--o{ DEMO_SEED_VERSION : tracks
```

`payment`-ийн `CHECK (num_nonnulls(reservation_id,ticket_id)=1)` нь payment яг нэг эх сурвалжид холбогдохыг батална. Хоёр талын холбоос optional харагдаж байгаа нь reservation болон queue тасалбар тус бүр төлбөртэй байх албагүй гэсэн утга; байвал тухайн source дээр `UNIQUE(business_id, reservation_id)` эсвэл `UNIQUE(business_id,ticket_id)`-ээр нэг төлбөр л байна. `rate_bucket` нь бизнесийн өгөгдөл биш, global key-тэй rate-limit хүснэгт; migration-д FK байхгүй. `employee_service` нь ажилтан/үйлчилгээний M:N холболтын хүснэгт. `reservation`-ийн давхцлын GiST exclusion constraint, partial queue индексүүд болон бүх CHECK дүрмийг [DATABASE_GUIDE_AZ.md](DATABASE_GUIDE_AZ.md)-д тайлбарлав.
