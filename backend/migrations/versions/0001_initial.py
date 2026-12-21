"""Initial tenant-scoped scheduling and operations schema."""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;
    CREATE TABLE business (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        slug text NOT NULL UNIQUE, name text NOT NULL, active boolean NOT NULL DEFAULT true,
        demo boolean NOT NULL DEFAULT false
    );
    CREATE TABLE admin_user (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id), email text NOT NULL,
        password_hash text NOT NULL, role text NOT NULL CHECK (role IN ('owner','staff')),
        active boolean NOT NULL DEFAULT true, UNIQUE(business_id, id), UNIQUE(business_id, email)
    );
    CREATE TABLE admin_session (
        token_hash text PRIMARY KEY, business_id uuid NOT NULL,
        user_id uuid NOT NULL, expires_at timestamptz NOT NULL,
        FOREIGN KEY (business_id,user_id) REFERENCES admin_user(business_id,id) ON DELETE CASCADE
    );
    CREATE INDEX admin_session_expiry ON admin_session(expires_at);
    CREATE TABLE rate_bucket (
        scope text NOT NULL, principal text NOT NULL, bucket bigint NOT NULL,
        hits integer NOT NULL CHECK (hits > 0), PRIMARY KEY(scope,principal,bucket)
    );
    CREATE INDEX rate_bucket_expiry ON rate_bucket(bucket);
    CREATE TABLE employee (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id), name text NOT NULL,
        title text NOT NULL DEFAULT '', active boolean NOT NULL DEFAULT true,
        UNIQUE(business_id,id)
    );
    CREATE TABLE service (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id), name_en text NOT NULL,
        name_az text NOT NULL, duration integer NOT NULL CHECK (duration BETWEEN 5 AND 480),
        price integer NOT NULL CHECK (price BETWEEN 0 AND 100000000),
        active boolean NOT NULL DEFAULT true, UNIQUE(business_id,id)
    );
    CREATE TABLE work_shift (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), business_id uuid NOT NULL,
        employee_id uuid NOT NULL, weekday integer NOT NULL CHECK (weekday BETWEEN 0 AND 6),
        starts integer NOT NULL CHECK (starts BETWEEN 0 AND 1439),
        ends integer NOT NULL CHECK (ends BETWEEN 1 AND 1440 AND ends > starts),
        FOREIGN KEY(business_id,employee_id) REFERENCES employee(business_id,id),
        CONSTRAINT shift_overlap EXCLUDE USING gist
            (business_id WITH =, employee_id WITH =, weekday WITH =, int4range(starts,ends) WITH &&)
    );
    CREATE TABLE customer (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), business_id uuid NOT NULL REFERENCES business(id),
        name text NOT NULL, phone text NOT NULL, notes text NOT NULL DEFAULT '',
        created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE(business_id,id), CONSTRAINT customer_phone UNIQUE(business_id,phone)
    );
    CREATE TABLE reservation (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), business_id uuid NOT NULL,
        employee_id uuid NOT NULL, customer_id uuid, service_id uuid,
        kind text NOT NULL CHECK (kind IN ('appointment','block')),
        status text NOT NULL,
        starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL CHECK (ends_at > starts_at),
        price integer CHECK (price BETWEEN 0 AND 100000000),
        tracking_hash text UNIQUE, reason text NOT NULL DEFAULT '',
        check_in_at timestamptz, finished_at timestamptz,
        created_at timestamptz NOT NULL DEFAULT now(),
        CHECK (
            (kind = 'block' AND status = 'blocked' AND service_id IS NULL AND customer_id IS NULL
             AND tracking_hash IS NULL AND price IS NULL) OR
            (kind = 'appointment' AND status IN ('pending','confirmed','serving','completed','cancelled','no_show')
             AND service_id IS NOT NULL AND customer_id IS NOT NULL AND tracking_hash IS NOT NULL AND price IS NOT NULL)
        ),
        FOREIGN KEY(business_id,employee_id) REFERENCES employee(business_id,id),
        FOREIGN KEY(business_id,customer_id) REFERENCES customer(business_id,id),
        FOREIGN KEY(business_id,service_id) REFERENCES service(business_id,id),
        UNIQUE(business_id,id),
        CONSTRAINT reservation_overlap EXCLUDE USING gist (
            business_id WITH =, employee_id WITH =, tstzrange(starts_at,ends_at,'[)') WITH &&
        ) WHERE (status IN ('pending','confirmed','serving','blocked'))
    );
    CREATE INDEX reservation_calendar ON reservation(business_id,starts_at);
    CREATE UNIQUE INDEX reservation_serving ON reservation(business_id,employee_id) WHERE status='serving';
    CREATE TABLE queue_counter (
        business_id uuid NOT NULL REFERENCES business(id), day date NOT NULL,
        last_number integer NOT NULL CHECK (last_number > 0), PRIMARY KEY(business_id,day)
    );
    CREATE TABLE queue_ticket (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), business_id uuid NOT NULL,
        customer_id uuid NOT NULL, service_id uuid NOT NULL, employee_id uuid,
        day date NOT NULL, number integer NOT NULL CHECK (number > 0),
        status text NOT NULL CHECK (status IN ('waiting','serving','completed','cancelled')),
        duration integer NOT NULL CHECK (duration BETWEEN 5 AND 480),
        price integer NOT NULL CHECK (price BETWEEN 0 AND 100000000),
        tracking_hash text NOT NULL UNIQUE,
        created_at timestamptz NOT NULL DEFAULT now(), started_at timestamptz, finished_at timestamptz,
        FOREIGN KEY(business_id,customer_id) REFERENCES customer(business_id,id),
        FOREIGN KEY(business_id,service_id) REFERENCES service(business_id,id),
        FOREIGN KEY(business_id,employee_id) REFERENCES employee(business_id,id),
        CHECK (status NOT IN ('serving','completed') OR (employee_id IS NOT NULL AND started_at IS NOT NULL)),
        UNIQUE(business_id, id), UNIQUE(business_id,day,number)
    );
    CREATE INDEX queue_board ON queue_ticket(business_id,day,status,number);
    CREATE UNIQUE INDEX queue_serving ON queue_ticket(business_id,employee_id) WHERE status='serving';
    CREATE UNIQUE INDEX queue_one_waiting_per_customer ON queue_ticket(business_id,day,customer_id)
        WHERE status IN ('waiting','serving');
    CREATE TABLE payment (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), business_id uuid NOT NULL,
        reservation_id uuid, ticket_id uuid, amount integer NOT NULL CHECK (amount BETWEEN 1 AND 100000000),
        method text NOT NULL CHECK (method IN ('cash','card','other')),
        recorded_by uuid NOT NULL, paid_at timestamptz NOT NULL DEFAULT now(),
        CHECK (num_nonnulls(reservation_id,ticket_id) = 1),
        FOREIGN KEY(business_id,reservation_id) REFERENCES reservation(business_id,id),
        FOREIGN KEY(business_id,ticket_id) REFERENCES queue_ticket(business_id,id),
        FOREIGN KEY(business_id,recorded_by) REFERENCES admin_user(business_id,id),
        UNIQUE(business_id,reservation_id), UNIQUE(business_id,ticket_id)
    );
    CREATE INDEX payment_report ON payment(business_id,paid_at);
    CREATE TABLE audit_event (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        business_id uuid NOT NULL REFERENCES business(id), actor_id uuid,
        action text NOT NULL, entity text NOT NULL, entity_id text,
        happened_at timestamptz NOT NULL DEFAULT now(),
        FOREIGN KEY(business_id,actor_id) REFERENCES admin_user(business_id,id)
    );
    CREATE INDEX audit_history ON audit_event(business_id,happened_at DESC,id DESC);
    """)


def downgrade():
    op.execute("""
    DROP TABLE audit_event, payment, queue_ticket, queue_counter, reservation, customer,
        work_shift, service, employee, rate_bucket, admin_session, admin_user, business
    """)
