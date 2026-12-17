import os

from dotenv import load_dotenv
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

load_dotenv()
Base = declarative_base()
url = os.getenv("DATABASE_URL") or "sqlite:///prewise.db"
engine = create_engine(
    url.replace("postgresql://", "postgresql+psycopg://", 1),
    hide_parameters=True,
    pool_pre_ping=True,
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
