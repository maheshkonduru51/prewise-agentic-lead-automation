import os

from backend.settings import configure
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    create_engine,
    func,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.engine import make_url

configure()
Base = declarative_base()
mode = os.getenv("LLM_MODE", "live").strip().lower()
if mode not in {"live", "mock"}:
    raise RuntimeError("LLM_MODE must be either 'live' or 'mock'.")
if os.getenv("PREWISE_ENV", "").strip().lower() in {"prod", "production"} and mode != "live":
    raise RuntimeError("Production runtime requires LLM_MODE=live.")
database_url = os.getenv("DATABASE_URL")
if not database_url:
    if mode == "live":
        raise RuntimeError("DATABASE_URL is required in LIVE mode; SQLite fallback is disabled.")
    database_url = "sqlite:///prewise.db"
url = make_url(database_url.replace("postgresql://", "postgresql+psycopg://", 1))
if mode == "live" and url.drivername.startswith("sqlite"):
    raise RuntimeError("SQLite is reserved for explicit offline/mock mode.")
if (url.host or "").endswith(".supabase.com") and url.query.get("sslmode") not in ("verify-ca", "verify-full"):
    url = url.update_query_dict({"sslmode": "require"})
engine = create_engine(
    url,
    hide_parameters=True,
    pool_pre_ping=True,
    **({"connect_args": {"prepare_threshold": None}, "pool_size": 2, "max_overflow": 3}
       if os.getenv("VERCEL") == "1" and url.drivername.startswith("postgresql") else {}),
)
Session = sessionmaker(engine, expire_on_commit=False)


class Row(Base):
    __abstract__ = True
    id = Column(Integer, primary_key=True)
    created = Column(DateTime(timezone=True), server_default=func.now(), index=True)


class Lead(Row):
    __tablename__ = "leads"
    email = Column(String(254), unique=True)
    phone = Column(String(16), unique=True)
    status = Column(String, index=True, default="NEW")
    source = Column(String)
    profile = Column(JSON)
    score = Column(JSON)
    route = Column(String)


class Receipt(Row):
    __tablename__ = "events"
    key = Column(String, unique=True, nullable=False)
    raw = Column(JSON, nullable=False)
    data = Column(JSON, nullable=False)
    lead_id = Column(ForeignKey("leads.id"), index=True)
    result = Column(JSON)


class Activity(Row):
    __tablename__ = "lead_activities"
    lead_id = Column(ForeignKey("leads.id"), index=True, nullable=False)
    detail = Column(String)


class Audit(Row):
    __tablename__ = "audit_logs"
    event_id = Column(ForeignKey("events.id"), index=True)
    detail = Column(JSON)


class Outbox(Row):
    __tablename__ = "message_outbox"
    event_id = Column(ForeignKey("events.id"), unique=True)
    lead_id = Column(ForeignKey("leads.id"), index=True)
    message = Column(String)
    state = Column(String)
    booking = Column(String)


class Review(Row):
    __tablename__ = "human_reviews"
    lead_id = Column(ForeignKey("leads.id"), index=True)
    reason = Column(String)
    resolution = Column(String)


class Error(Row):
    __tablename__ = "processing_errors"
    event_id = Column(ForeignKey("events.id"), index=True)
    kind = Column(String)
    state = Column(String, default="open")


class Evaluation(Row):
    __tablename__ = "evaluation_results"
    report = Column(JSON)


class QualificationRecord(Row):
    __tablename__ = "qualifications"
    event_id = Column(ForeignKey("events.id"), nullable=False, index=True)
    profile = Column(JSON, nullable=False)
    model = Column(JSON, nullable=False)


class FollowUp(Row):
    __tablename__ = "follow_ups"
    outbox_id = Column(ForeignKey("message_outbox.id"), nullable=False, unique=True)
    purpose = Column(String, nullable=False)


class Integration(Row):
    __tablename__ = "integration_connections"
    source = Column(String, nullable=False, unique=True)
    last_event_id = Column(ForeignKey("events.id"), nullable=False, index=False)


from sqlalchemy import Index

Index("ix_integration_last_event", Integration.last_event_id)
