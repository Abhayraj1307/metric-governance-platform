"""
Audit trail. Appends one immutable row per pipeline run to data/out/audit_log.csv
(run_id, timestamps, actor, scenario, period, row counts, results, status). This is
the "who ran what, when, and with what outcome" record a governance platform needs.
"""
from __future__ import annotations
import csv
import getpass
import os
import time
import uuid

from ops.config import settings

FIELDS = ["run_id", "started_at", "finished_at", "actor", "scenario",
          "period_start", "period_end", "source_rows", "status",
          "variance_explained_pct", "issues_opened", "notes"]


def new_run_id() -> str:
    return uuid.uuid4().hex[:12]


def record(row: dict) -> str:
    path = os.path.join(settings.out_dir, "audit_log.csv")
    os.makedirs(settings.out_dir, exist_ok=True)
    exists = os.path.exists(path)
    full = {k: row.get(k, "") for k in FIELDS}
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if not exists:
            w.writeheader()
        w.writerow(full)
    return path


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def actor() -> str:
    try:
        return os.getenv("RUN_ACTOR") or getpass.getuser()
    except Exception:  # pragma: no cover
        return "unknown"
