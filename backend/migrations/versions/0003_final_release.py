"""Support separate walk-in calls and localized specialist profiles."""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE employee ADD COLUMN title_az text NOT NULL DEFAULT '';
        CREATE TABLE employee_photo (
            business_id uuid NOT NULL,
            employee_id uuid NOT NULL,
            media_type text NOT NULL CHECK (media_type IN ('image/png','image/jpeg','image/webp')),
            content bytea NOT NULL CHECK (octet_length(content) BETWEEN 12 AND 204800),
            PRIMARY KEY (business_id,employee_id),
            FOREIGN KEY (business_id,employee_id) REFERENCES employee(business_id,id) ON DELETE CASCADE
        );
        ALTER TABLE queue_ticket ADD COLUMN call_expires_at timestamptz;
        ALTER TABLE queue_ticket DROP CONSTRAINT queue_ticket_status_check;
        ALTER TABLE queue_ticket ADD CONSTRAINT queue_ticket_status_check CHECK
            (status IN ('waiting','called','serving','completed','cancelled','expired','skipped'));
        ALTER TABLE queue_ticket ADD CONSTRAINT queue_call_fields CHECK
            (status <> 'called' OR (employee_id IS NOT NULL AND call_expires_at IS NOT NULL));
        DROP INDEX queue_serving;
        CREATE UNIQUE INDEX queue_serving ON queue_ticket(business_id,employee_id)
            WHERE status IN ('called','serving');
        DROP INDEX queue_one_waiting_per_customer;
        CREATE UNIQUE INDEX queue_one_waiting_per_customer ON queue_ticket(business_id,day,customer_id)
            WHERE status IN ('waiting','called','serving');
    """)


def downgrade():
    op.execute("""
        UPDATE queue_ticket SET status='cancelled' WHERE status IN ('called','skipped');
        ALTER TABLE queue_ticket DROP CONSTRAINT queue_call_fields;
        ALTER TABLE queue_ticket DROP CONSTRAINT queue_ticket_status_check;
        ALTER TABLE queue_ticket ADD CONSTRAINT queue_ticket_status_check
            CHECK (status IN ('waiting','serving','completed','cancelled','expired'));
        ALTER TABLE queue_ticket DROP COLUMN call_expires_at;
        DROP INDEX queue_serving;
        CREATE UNIQUE INDEX queue_serving ON queue_ticket(business_id,employee_id) WHERE status='serving';
        DROP INDEX queue_one_waiting_per_customer;
        CREATE UNIQUE INDEX queue_one_waiting_per_customer ON queue_ticket(business_id,day,customer_id)
            WHERE status IN ('waiting','serving');
        DROP TABLE employee_photo;
        ALTER TABLE employee DROP COLUMN title_az;
    """)
