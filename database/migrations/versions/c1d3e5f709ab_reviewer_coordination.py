"""Add private coordination and isolated reviewer storage."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c1d3e5f709ab"
down_revision = "9a21bc913a71"
branch_labels = None
depends_on = None

TABLES = ("workflow_leases", "workflow_stops", "workflow_progress",
          "reviewer_sessions", "reviewer_runs", "reviewer_limits")


def upgrade():
    op.create_table("workflow_leases",
        sa.Column("name", sa.Text(), primary_key=True),
        sa.Column("owner", sa.Text(), nullable=False),
        sa.Column("fence", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("workflow_stops",
        sa.Column("identity_hash", sa.String(64), primary_key=True),
        sa.Column("operation_hash", sa.String(64), primary_key=True))
    op.create_table("workflow_progress",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("stage", sa.String(40), nullable=False),
        sa.Column("retrying", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("reviewer_sessions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("snapshot", sa.LargeBinary()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_table("reviewer_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(64), sa.ForeignKey("reviewer_sessions.id"), nullable=False),
        sa.Column("sample_id", sa.String(20), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("stage", sa.String(40), nullable=False),
        sa.Column("result", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index("ix_reviewer_runs_session", "reviewer_runs", ["session_id"])
    op.create_table("reviewer_limits",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False))
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON TABLE {table} FROM PUBLIC")
            for role in ("anon", "authenticated"):
                op.execute(f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN REVOKE ALL ON TABLE {table} FROM {role}; END IF; END $$")


def downgrade():
    raise RuntimeError("Data-preserving migration: downgrade requires a separately reviewed plan")
