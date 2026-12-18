"""Check an existing migrated PostgreSQL database in a rollback-only transaction."""

import secrets
from sqlalchemy import inspect, text
from backend.db import Base, engine


def verify():
    if engine.dialect.name != "postgresql":
        raise SystemExit("PostgreSQL DATABASE_URL required. No test performed.")
    with engine.connect() as conn:
        missing = set(Base.metadata.tables) - set(inspect(conn).get_table_names())
        if missing:
            raise SystemExit("Missing tables: " + ", ".join(sorted(missing)))
        marker = secrets.token_hex(12)
        with conn.begin_nested() as tx:
            stmt = text(
                "insert into leads(source,status,route) values ('verification','NEW',:tag) returning id"
            )
            key = conn.scalar(stmt, dict(tag=marker))
            if (
                conn.scalar(text("select route from leads where id=:id"), dict(id=key))
                != marker
            ):
                raise RuntimeError("Readback failed")
            tx.rollback()
        if conn.scalar(
            text("select count(*) from leads where route=:tag"), dict(tag=marker)
        ):
            raise RuntimeError("Rollback verification failed")
        conn.rollback()
    print("PostgreSQL schema, insert, readback and rollback verified.")


if __name__ == "__main__":
    verify()
