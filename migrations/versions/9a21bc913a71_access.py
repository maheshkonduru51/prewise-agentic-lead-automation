"""Restrict PostgreSQL browser roles and index the latest receipt."""

from alembic import op

revision = "9a21bc913a71"
down_revision = "261775d35283"
tables = "events leads lead_activities qualifications follow_ups audit_logs processing_errors message_outbox evaluation_results human_reviews integration_connections alembic_version".split()


def upgrade():
    op.create_index(
        "ix_integration_last_event", "integration_connections", ["last_event_id"]
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in tables:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON TABLE {table} FROM PUBLIC")
            for role in ["anon", "authenticated"]:
                op.execute(
                    f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN REVOKE ALL ON TABLE {table} FROM {role}; END IF; END $$"
                )


def downgrade():
    op.drop_index("ix_integration_last_event", table_name="integration_connections")
    # Preserve access restrictions on downgrade.
