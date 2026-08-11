"""
SLA & data-freshness gate.

Runs after the pipeline and fails LOUDLY (non-zero exit) if an operational
guarantee is breached, so a scheduler / CI can alert. Checks:
  1. Freshness  — required outputs exist and were written within MAX_AGE_HRS.
  2. Integrity  — net-revenue variance is fully explained (residual < $0.01).
  3. Parity     — the last parity report (if present) passed.
  4. Governance — every metric has an approved version in the registry.

Usage:  python scripts/sla_checks.py   (exit 0 = all green, 1 = breach)
"""
from __future__ import annotations
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ops.config import settings          # noqa: E402
from ops.logging_config import get_logger  # noqa: E402

log = get_logger("sla")
MAX_AGE_HRS = float(os.getenv("SLA_MAX_AGE_HRS", "26"))  # daily job + grace
REQUIRED = ["metric_versions.csv", "net_revenue_variance.csv",
            "net_revenue_decomposition.csv", "reconciliation_issues.csv"]


def _fail(checks, name, msg):
    checks.append((name, False, msg))
    log.error("SLA breach", extra={"stage": name})


def _ok(checks, name):
    checks.append((name, True, "ok"))


def main() -> int:
    out = settings.out_dir
    checks: list[tuple[str, bool, str]] = []

    # 1. freshness
    for f in REQUIRED:
        p = os.path.join(out, f)
        if not os.path.exists(p):
            _fail(checks, f"freshness:{f}", "missing")
        else:
            age_hrs = (time.time() - os.path.getmtime(p)) / 3600
            if age_hrs > MAX_AGE_HRS:
                _fail(checks, f"freshness:{f}", f"stale {age_hrs:.1f}h > {MAX_AGE_HRS}h")
            else:
                _ok(checks, f"freshness:{f}")

    # 2. integrity — variance fully explained
    try:
        v = pd.read_csv(os.path.join(out, "net_revenue_variance.csv")).iloc[0]
        d = pd.read_csv(os.path.join(out, "net_revenue_decomposition.csv"))
        residual = abs(d.variance_contribution.sum() - v.signed_variance)
        (_ok if residual < 0.01 else lambda c, n: _fail(c, n, f"residual={residual:.4f}"))(
            checks, "integrity:variance_explained")
    except Exception as ex:  # noqa: BLE001
        _fail(checks, "integrity:variance_explained", str(ex))

    # 3. parity (best-effort, from the evidence log if present)
    par = os.path.join(settings.out_dir, "..", "..", "evidence", "parity_report.txt")
    if os.path.exists(par):
        txt = open(par).read()
        (_ok if "PASSED" in txt else lambda c, n: _fail(c, n, "parity not PASSED"))(
            checks, "parity")

    # 4. governance — every metric has an approved version
    reg = pd.read_csv(os.path.join(settings.seeds_dir, "metric_registry.csv"))
    if reg.current_approved_version.isna().any():
        _fail(checks, "governance:approved_versions", "missing approved version")
    else:
        _ok(checks, "governance:approved_versions")

    breaches = [c for c in checks if not c[1]]
    print(f"{'CHECK':45} RESULT")
    for name, ok, msg in checks:
        print(f"{name:45} {'PASS' if ok else 'FAIL — ' + msg}")
    print(f"\n{len(checks) - len(breaches)}/{len(checks)} checks passed.")
    if breaches:
        print("SLA GATE: FAILED")
        return 1
    print("SLA GATE: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
