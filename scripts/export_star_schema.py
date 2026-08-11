"""
Export a Power BI-ready STAR SCHEMA from the reconciliation outputs.

Produces conformed dimensions + fact tables under bi/powerbi/star_schema/ that
Power BI (or any BI tool) can import and model with relationships:

  dim_metric      (metric_id, metric, display_type, unit, approved_version, owner, approver)
  dim_version     (metric, version, is_approved, definition_summary)
  dim_period      (period, year, month)
  fact_metric_values (metric, version, period, value)   [grain: metric x version x period]
  fact_issues     (issue_id, metric, alternative_version, period, signed_variance, severity, status)

Usage:  python scripts/export_star_schema.py
"""
from __future__ import annotations
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ops.config import settings          # noqa: E402
from ops.logging_config import get_logger  # noqa: E402

log = get_logger("star_export")
OUT = os.path.join(os.path.dirname(__file__), "..", "bi", "powerbi", "star_schema")


def main():
    os.makedirs(OUT, exist_ok=True)
    reg = pd.read_csv(os.path.join(settings.seeds_dir, "metric_registry.csv"))
    own = pd.read_csv(os.path.join(settings.seeds_dir, "metric_owner.csv"))
    ver = pd.read_csv(os.path.join(settings.seeds_dir, "metric_version.csv"))
    mv = pd.read_csv(os.path.join(settings.out_dir, "metric_versions.csv"))
    ts = pd.read_csv(os.path.join(settings.out_dir, "agreement_timeseries.csv"))
    iss = pd.read_csv(os.path.join(settings.out_dir, "reconciliation_issues.csv"))

    period = settings.period_start[:7]

    # dim_metric
    dim_metric = reg.merge(own, on="metric_id", how="left")[
        ["metric_id", "metric_name", "display_type", "unit", "current_approved_version",
         "business_owner", "approver"]].rename(columns={
            "metric_name": "metric", "current_approved_version": "approved_version",
            "business_owner": "owner"})
    dim_metric.to_csv(os.path.join(OUT, "dim_metric.csv"), index=False)

    # dim_version
    id2name = dict(zip(reg.metric_id, reg.metric_name))
    dim_version = ver.copy()
    dim_version["metric"] = dim_version.metric_id.map(id2name)
    dim_version[["metric", "version", "is_approved", "definition_summary"]].to_csv(
        os.path.join(OUT, "dim_version.csv"), index=False)

    # dim_period (from the agreement trend)
    dim_period = pd.DataFrame({"period": ts.period.unique()})
    dim_period["year"] = dim_period.period.str[:4].astype(int)
    dim_period["month"] = dim_period.period.str[5:7].astype(int)
    dim_period.to_csv(os.path.join(OUT, "dim_period.csv"), index=False)

    # fact_metric_values (current period snapshot) + net-revenue trend across periods
    fmv = mv.copy()
    fmv["period"] = period
    trend = ts.melt(id_vars=["period"],
                    value_vars=["net_revenue_finance", "net_revenue_exec"],
                    var_name="version", value_name="value")
    trend["metric"] = "net_revenue"
    trend["version"] = trend.version.map({"net_revenue_finance": "A_finance_canonical",
                                          "net_revenue_exec": "B_exec_created_no_refund_deduct"})
    fact = pd.concat([fmv[["metric", "version", "period", "value"]],
                      trend[["metric", "version", "period", "value"]]], ignore_index=True)
    fact.drop_duplicates(subset=["metric", "version", "period"]).to_csv(
        os.path.join(OUT, "fact_metric_values.csv"), index=False)

    # fact_issues
    keep = [c for c in ["issue_id", "metric", "alternative_version", "period",
                        "signed_variance", "absolute_variance", "pct_variance",
                        "severity", "materiality_status", "status", "owner", "approver"]
            if c in iss.columns]
    iss[keep].to_csv(os.path.join(OUT, "fact_issues.csv"), index=False)

    log.info("star schema exported", extra={"stage": "export"})
    print("Star schema written to", os.path.abspath(OUT))
    for f in sorted(os.listdir(OUT)):
        print("  ", f)


if __name__ == "__main__":
    main()
