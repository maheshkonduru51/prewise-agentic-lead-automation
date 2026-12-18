"""Back up and reset the explicitly identified synthetic demo session."""
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import inspect
from backend.db import (Session, Lead, Receipt, Activity, Audit, Outbox, Review,
                       Error, Evaluation, QualificationRecord, FollowUp, Integration)

KEYS = {
 "website:LIVE-C01-14869299be76", "website:LIVE-C07-eccd15aebe48",
 "website:LIVE-C13-d16d1f0c0ad9", "instagram:LIVE-C24-d042c8618208",
 "website:C01", "instagram:C02", "website:C07", "website:C09", "website:C13",
 "website-simulated:prewise-recording:C01:43312975-4e45-41eb-8b85-eae168e0c9a0",
}

def run():
    if len(sys.argv) != 3 or sys.argv[1] not in ("backup", "reset"):
        raise SystemExit("Usage: python -m scripts.reset_demo_session backup|reset <private-backup-path>")
    path = Path(sys.argv[2]).resolve()
    root = Path.cwd().resolve()
    if path.is_relative_to(root):
        raise SystemExit("Backup must be outside the repository.")
    with Session.begin() as s:
        events = s.query(Receipt).filter(Receipt.key.in_(KEYS)).all()
        if {e.key for e in events} != KEYS:
            raise SystemExit("Demo event set changed. Review ownership before reset.")
        eids = {e.id for e in events}
        lids = {e.lead_id for e in events if e.lead_id is not None}
        if s.query(Receipt).filter(Receipt.lead_id.in_(lids), ~Receipt.id.in_(eids)).count():
            raise SystemExit("A lead has other events. Reset stopped.")
        leads = s.query(Lead).filter(Lead.id.in_(lids)).all()
        if any(not l.email or not l.email.lower().endswith("@example.com") for l in leads):
            raise SystemExit("A lead lacks a synthetic email. Reset stopped.")
        out = s.query(Outbox).filter(Outbox.event_id.in_(eids)).all()
        oids = {o.id for o in out}
        tables = [
          (Lead, leads), (Receipt, events),
          (Activity, s.query(Activity).filter(Activity.lead_id.in_(lids)).all()),
          (Review, s.query(Review).filter(Review.lead_id.in_(lids)).all()),
          (Audit, s.query(Audit).filter(Audit.event_id.in_(eids)).all()),
          (Error, s.query(Error).filter(Error.event_id.in_(eids)).all()),
          (QualificationRecord, s.query(QualificationRecord).filter(QualificationRecord.event_id.in_(eids)).all()),
          (FollowUp, s.query(FollowUp).filter(FollowUp.outbox_id.in_(oids)).all()),
          (Outbox, out),
          (Integration, s.query(Integration).filter(Integration.last_event_id.in_(eids)).all()),
          (Evaluation, [v for v in s.query(Evaluation).all() if isinstance(v.report,dict) and v.report.get("event_record_id") in eids]),
        ]
        snapshot = {t.__tablename__: [{c.key: getattr(row,c.key) for c in inspect(t).columns} for row in rows] for t,rows in tables}
        encoded = json.dumps(snapshot, default=str, sort_keys=True, indent=2)
        if sys.argv[1] == "backup":
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as f: f.write(encoded)
            if json.loads(path.read_text(encoding="utf-8")) != json.loads(encoded):
                raise SystemExit("Backup verification failed.")
        else:
            if not path.is_file() or json.loads(path.read_text(encoding="utf-8")) != json.loads(encoded):
                raise SystemExit("Verified backup does not match current rows. Reset stopped.")
            # Delete children before parents. Never truncate or change schema.
            for t in [Evaluation, Integration, FollowUp, Outbox, QualificationRecord, Error, Audit, Review, Activity, Receipt, Lead]:
                for typ, rows in tables:
                    if typ is t:
                        for row in rows: s.delete(row)
                        s.flush()
        print(sys.argv[1], {t.__tablename__:len(rows) for t,rows in tables})

if __name__ == "__main__":
    run()
