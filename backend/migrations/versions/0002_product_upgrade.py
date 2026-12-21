"""Add tenant-scoped skills, profiles, expenses and notification history."""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    ALTER TABLE business
        ADD COLUMN address text NOT NULL DEFAULT '',
        ADD COLUMN phone text NOT NULL DEFAULT '',
        ADD COLUMN website text NOT NULL DEFAULT '',
        ADD COLUMN social_url text NOT NULL DEFAULT '',
        ADD COLUMN description_en text NOT NULL DEFAULT '',
        ADD COLUMN description_az text NOT NULL DEFAULT '',
        ADD COLUMN opening_hours jsonb NOT NULL DEFAULT '[]',
        ADD COLUMN notify_bookings boolean NOT NULL DEFAULT true,
        ADD COLUMN notify_queue boolean NOT NULL DEFAULT true;
    ALTER TABLE employee
        ADD COLUMN bio_en text NOT NULL DEFAULT '',
        ADD COLUMN bio_az text NOT NULL DEFAULT '';
    CREATE TABLE service_category (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id),
        slug text NOT NULL,
        name_en text NOT NULL,
        name_az text NOT NULL,
        UNIQUE (business_id,id),
        UNIQUE (business_id,slug)
    );
    CREATE UNIQUE INDEX service_category_name ON service_category(business_id,lower(name_en));
    ALTER TABLE service
        ADD COLUMN category_id uuid,
        ADD COLUMN description_en text NOT NULL DEFAULT '',
        ADD COLUMN description_az text NOT NULL DEFAULT '',
        ADD CONSTRAINT service_category_tenant FOREIGN KEY (business_id,category_id)
            REFERENCES service_category(business_id,id) ON DELETE SET NULL (category_id);
    CREATE TABLE employee_service (
        business_id uuid NOT NULL,
        employee_id uuid NOT NULL,
        service_id uuid NOT NULL,
        PRIMARY KEY (business_id,employee_id,service_id),
        FOREIGN KEY (business_id,employee_id) REFERENCES employee(business_id,id),
        FOREIGN KEY (business_id,service_id) REFERENCES service(business_id,id)
    );
    CREATE INDEX employee_service_by_service ON employee_service(business_id,service_id,employee_id);
    INSERT INTO employee_service (business_id,employee_id,service_id)
        SELECT e.business_id,e.id,s.id FROM employee e JOIN service s USING (business_id);
    CREATE TABLE expense_category (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id),
        name text NOT NULL,
        UNIQUE (business_id,id),
        UNIQUE (business_id,name)
    );
    CREATE TABLE expense (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL,
        category_id uuid NOT NULL,
        day date NOT NULL,
        amount integer NOT NULL CHECK (amount BETWEEN 1 AND 100000000),
        description text NOT NULL,
        FOREIGN KEY (business_id,category_id) REFERENCES expense_category(business_id,id)
    );
    CREATE INDEX expense_day ON expense(business_id,day,id);
    CREATE TABLE notification_event (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        business_id uuid NOT NULL REFERENCES business(id),
        kind text NOT NULL CHECK (kind IN ('appointment','ticket')),
        status text NOT NULL CHECK (status IN ('queued','delivered','failed','disabled')),
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX notification_recent ON notification_event(business_id,created_at DESC,id);
    CREATE TABLE demo_seed_version (
        business_id uuid NOT NULL REFERENCES business(id),
        version text NOT NULL,
        PRIMARY KEY (business_id,version)
    );
    ALTER TABLE queue_ticket DROP CONSTRAINT queue_ticket_status_check;
    ALTER TABLE queue_ticket ADD CONSTRAINT queue_ticket_status_check
        CHECK (status IN ('waiting','serving','completed','cancelled','expired'));
    """)


def downgrade():
    op.execute("""
    UPDATE queue_ticket SET status='cancelled' WHERE status='expired';
    ALTER TABLE queue_ticket DROP CONSTRAINT queue_ticket_status_check;
    ALTER TABLE queue_ticket ADD CONSTRAINT queue_ticket_status_check
        CHECK (status IN ('waiting','serving','completed','cancelled'));
    DROP TABLE demo_seed_version, notification_event, expense, expense_category, employee_service;
    ALTER TABLE service DROP COLUMN category_id, DROP COLUMN description_en, DROP COLUMN description_az;
    DROP TABLE service_category;
    ALTER TABLE employee DROP COLUMN bio_en, DROP COLUMN bio_az;
    ALTER TABLE business DROP COLUMN address, DROP COLUMN phone, DROP COLUMN website, DROP COLUMN social_url,
        DROP COLUMN description_en, DROP COLUMN description_az, DROP COLUMN opening_hours,
        DROP COLUMN notify_bookings, DROP COLUMN notify_queue;
    """)
