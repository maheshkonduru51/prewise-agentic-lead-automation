"""Opt-in PostgreSQL integration checks. Uses synthetic coordination and reviewer rows only."""
import os
import subprocess
import sys
from uuid import uuid4

from sqlalchemy import text
from backend.db import Session
from backend.coordination import has_stop, lease, stop_signal
from backend.progress import request_id, stage, get_progress


def worker(mode, key):
    if mode == "hold":
        with Session.begin() as s, lease(s):
            print("locked", flush=True)
            sys.stdin.readline()
    elif mode == "observe":
        with Session.begin() as s:
            available = s.execute(text("SELECT pg_try_advisory_xact_lock(782410396)")).scalar_one()
            stopped = has_stop(s, [key])
        token = request_id.set(key)
        try:
            stage("Integration check")
        finally:
            request_id.reset(token)
        print(f"{available},{stopped}", flush=True)
    elif mode == "read":
        print(get_progress(key).get("stage"), flush=True)


def main():
    key = str(uuid4())
    with stop_signal([key], "integration:" + key):
        holder = subprocess.Popen([sys.executable, "-m", "scripts.check_shared_coordination", "hold", key],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            assert holder.stdout.readline().strip() == "locked"
            observed = subprocess.check_output([sys.executable, "-m", "scripts.check_shared_coordination", "observe", key], text=True).strip()
            assert observed == "False,True", observed
            read = subprocess.check_output([sys.executable, "-m", "scripts.check_shared_coordination", "read", key], text=True).strip()
            assert read == "Integration check", read
        finally:
            holder.communicate("\n", timeout=30)
        assert holder.returncode == 0
    print("Separate processes: mutual exclusion, visible stop signal and shared progress passed.")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        worker(sys.argv[1], sys.argv[2])
    else:
        main()
