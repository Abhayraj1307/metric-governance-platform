"""
Parity check: dbt metric tables vs the Python reconciliation engine.

Proves the two implementations agree. This is a STRICT check:
  - the version SET must be identical per metric (no silent inner-join drops);
  - every value must match to the cent;
  - there must be exactly 5 metrics x 3 versions = 15 comparisons.

Usage:
  # after `python scripts/run_reconciliation.py` and a `dbt build`
  GOV_DUCKDB=/tmp/dbt_gov.duckdb python scripts/check_parity.py
"""
from __future__ import annotations
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import duckdb
import pandas as pd

HERE = os.path.dirname(__file__)
PY_OUT = os.path.join(HERE, "..", "data", "out", "metric_versions.csv")
DBT_DB = os.environ.get("GOV_DUCKDB", "/tmp/dbt_gov.duckdb")

TABLES = {
    "net_revenue": "metric_net_revenue",
    "gross_revenue": "metric_gross_revenue",
    "completed_orders": "metric_completed_orders",
    "active_customers": "metric_active_customers",
    "on_time_delivery_rate": "metric_on_time_delivery_rate",
}
# how each metric is compared: money to exact cents, counts as integers, rates to 1e-6
COMPARE = {
    "net_revenue": "cents", "gross_revenue": "cents",
    "completed_orders": "int", "active_customers": "int",
    "on_time_delivery_rate": "rate",
}
EXPECTED_METRICS = 5
EXPECTED_VERSIONS_PER_METRIC = 3


def norm(metric, val):
    """Canonicalise a value for EXACT comparison (no fuzzy tolerance)."""
    kind = COMPARE[metric]
    if kind == "cents":
        return Decimal(str(val)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    if kind == "int":
        return int(round(float(val)))
    return Decimal(str(val)).quantize(Decimal("0.000001"), ROUND_HALF_UP)


def main():
    py = pd.read_csv(PY_OUT)
    con = duckdb.connect(DBT_DB, read_only=True)
    rows = []
    for metric, tbl in TABLES.items():
        try:
            d = con.execute(f"select version, value from main_metrics.{tbl}").df()
        except Exception as ex:  # noqa: BLE001
            print(f"Could not read dbt table {tbl}: {ex}")
            sys.exit(2)
        p = py[py.metric == metric][["version", "value"]]

        # 1. no duplicate versions on either side
        assert p.version.is_unique, f"{metric}: duplicate versions in Python output"
        assert d.version.is_unique, f"{metric}: duplicate versions in dbt output"
        # 2. the version SETS must be identical (catches missing/extra versions)
        py_set, dbt_set = set(p.version), set(d.version)
        assert py_set == dbt_set, (
            f"{metric}: version set mismatch. "
            f"python-only={py_set - dbt_set}; dbt-only={dbt_set - py_set}")
        # 3. exactly three versions per metric
        assert len(py_set) == EXPECTED_VERSIONS_PER_METRIC, \
            f"{metric}: expected {EXPECTED_VERSIONS_PER_METRIC} versions, got {len(py_set)}"

        m = p.merge(d, on="version", how="outer", suffixes=("_py", "_dbt"))
        for r in m.itertuples():
            match = pd.notna(r.value_py) and pd.notna(r.value_dbt) and \
                norm(metric, r.value_py) == norm(metric, r.value_dbt)   # EXACT, no tolerance
            rows.append((metric, r.version, round(r.value_py, 4), round(r.value_dbt, 4), match))

    res = pd.DataFrame(rows, columns=["metric", "version", "python", "dbt", "match"])
    print(res.to_string(index=False))
    print(f"\nParity: {res.match.sum()}/{len(res)} versions agree.")

    # 4. hard guarantees on completeness and correctness
    assert len(res) == EXPECTED_METRICS * EXPECTED_VERSIONS_PER_METRIC, \
        f"Expected 15 comparisons, got {len(res)}"
    assert res["metric"].nunique() == EXPECTED_METRICS, "Expected 5 distinct metrics"
    assert res.groupby("metric").size().eq(EXPECTED_VERSIONS_PER_METRIC).all(), \
        "Every metric must have exactly 3 versions"
    assert res["match"].all(), "PARITY FAILED: Python and dbt disagree on at least one version."
    print("PARITY CHECK: PASSED (Python == dbt; 5 metrics x 3 versions = 15/15)")


if __name__ == "__main__":
    main()
