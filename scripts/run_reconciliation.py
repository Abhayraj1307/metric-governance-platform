"""
Reconciliation engine.

Loads the synthetic CSVs into DuckDB, computes THREE competing definitions of
each of the five core metrics, computes variance (signed, absolute, percentage),
decomposes the net-revenue variance into named business-rule causes, and emits a
dynamic reconciliation-issue table driven by per-metric materiality thresholds.

CANONICAL DEFINITIONS (match governance/contracts/ exactly):
  net_revenue  A_finance_canonical -> payment-approved basis; EXCLUDES canceled
               orders, test accounts and failed payments; refunds deducted in the
               refund month. (approved contract, v2.1)

The decomposition is EXACT by construction: every competing version is a sum of
per-record signed contributions, and the "causes" are a grouping of those same
contributions by the reason two versions disagree on a record. Grouping exact
deltas always reconciles; we assert the residual is < $0.01.

Usage:
  python scripts/run_reconciliation.py --period-start 2026-06-01 --period-end 2026-07-01
"""
from __future__ import annotations
import argparse
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import duckdb
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ops import audit  # noqa: E402
from ops.logging_config import get_logger  # noqa: E402

log = get_logger("reconciliation")

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "data", "synthetic")
OUT = os.path.join(HERE, "..", "data", "out")
SEEDS = os.path.join(HERE, "..", "dbt", "metric_governance", "seeds")
DB = os.environ.get("GOV_DUCKDB", os.path.join(HERE, "..", "data", "governance.duckdb"))


# ---------------------------------------------------------------- load
def load(con):
    """Ingest raw CSVs into a raw schema (ingestion separate from transforms),
    then build the analytics-ready `base` order table."""
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for t in ["customers", "orders", "order_items", "payments", "refunds",
              "deliveries", "products", "sellers"]:
        con.execute(f"CREATE OR REPLACE TABLE raw.{t} AS "
                    f"SELECT * FROM read_csv_auto('{os.path.join(DATA, t + '.csv')}', header=true)")

    con.execute("""
        CREATE OR REPLACE TABLE order_gross AS
        SELECT order_id, SUM(price + freight_value) AS gross_value
        FROM raw.order_items GROUP BY order_id;

        CREATE OR REPLACE TABLE orders_dedup AS
        SELECT * FROM (
          SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_created_at) rn
          FROM raw.orders) WHERE rn = 1;

        CREATE OR REPLACE TABLE base AS
        SELECT o.order_id, o.customer_id, o.order_status,
               TRY_CAST(o.order_created_at AS TIMESTAMP)     AS created_at,
               TRY_CAST(o.payment_approved_at AS TIMESTAMP)  AS approved_at,
               TRY_CAST(o.delivered_at AS TIMESTAMP)         AS delivered_at,
               TRY_CAST(o.estimated_delivery_at AS TIMESTAMP) AS est_delivery_at,
               COALESCE(g.gross_value, 0)                   AS gross_value,
               c.customer_unique_id,
               COALESCE(c.is_test_account, 0)               AS is_test_account,
               (TRY_CAST(o.payment_approved_at AS TIMESTAMP) IS NOT NULL) AS has_payment
        FROM orders_dedup o
        LEFT JOIN order_gross g USING (order_id)
        LEFT JOIN raw.customers c USING (customer_id);
    """)


def win(col, s, e):
    return f"({col} >= TIMESTAMP '{s}' AND {col} < TIMESTAMP '{e}')"


# ---------------------------------------------------------------- metric versions
def metric_versions(con, s, e):
    """5 metrics x 3 competing definitions. Canonical versions match the contracts."""
    # Refunds are handled at the REFUND-RECORD grain (never pre-aggregated to the
    # order with MIN(date)), so a later-month refund is deducted in its own month.
    q = f"""
    WITH b AS (SELECT * FROM base)
    SELECT * FROM (
      -- GROSS REVENUE (no refund deduction; exclude test accounts) -------------
      SELECT 'gross_revenue' AS metric, 'A_created_basis' AS "version",
             SUM(CASE WHEN {win('created_at', s, e)} AND is_test_account = 0 THEN gross_value END) AS value FROM b
      UNION ALL SELECT 'gross_revenue', 'B_approval_basis',
             SUM(CASE WHEN {win('approved_at', s, e)} AND is_test_account = 0 AND has_payment THEN gross_value END) FROM b
      UNION ALL SELECT 'gross_revenue', 'C_delivered_basis',
             SUM(CASE WHEN {win('delivered_at', s, e)} AND is_test_account = 0 THEN gross_value END) FROM b

      -- NET REVENUE -----------------------------------------------------------
      -- A canonical: approval basis, EXCLUDE canceled + test + failed, refunds in refund month
      UNION ALL SELECT 'net_revenue', 'A_finance_canonical',
             SUM(CASE WHEN {win('approved_at', s, e)} AND order_status <> 'canceled'
                      AND is_test_account = 0 AND has_payment THEN gross_value END)
           - COALESCE((SELECT SUM(rf.refund_amount) FROM raw.refunds rf JOIN b b2 USING (order_id)
                       WHERE {win('rf.refund_created_at::TIMESTAMP', s, e)} AND b2.order_status <> 'canceled'
                         AND b2.is_test_account = 0), 0) FROM b
      -- B exec dashboard: created basis, exclude canceled, NO refund deduction, INCLUDES test accounts
      UNION ALL SELECT 'net_revenue', 'B_exec_created_no_refund_deduct',
             SUM(CASE WHEN {win('created_at', s, e)} AND order_status <> 'canceled' THEN gross_value END) FROM b
      -- C analyst delivered-only: exclude canceled + test, deduct returns (full refunds)
      UNION ALL SELECT 'net_revenue', 'C_analyst_delivered_only',
             SUM(CASE WHEN {win('delivered_at', s, e)} AND order_status <> 'canceled'
                      AND is_test_account = 0 THEN gross_value END)
           - COALESCE((SELECT SUM(rf.refund_amount) FROM raw.refunds rf JOIN b b2 USING (order_id)
                       WHERE rf.is_full_refund = 1 AND {win('b2.delivered_at', s, e)}
                         AND b2.order_status <> 'canceled' AND b2.is_test_account = 0), 0) FROM b

      -- COMPLETED ORDERS ------------------------------------------------------
      UNION ALL SELECT 'completed_orders', 'A_ops_delivered',
             COUNT(DISTINCT CASE WHEN {win('delivered_at', s, e)} AND order_status = 'delivered' THEN order_id END) FROM b
      UNION ALL SELECT 'completed_orders', 'B_product_created_not_canceled',
             COUNT(DISTINCT CASE WHEN {win('created_at', s, e)} AND order_status <> 'canceled' THEN order_id END) FROM b
      UNION ALL SELECT 'completed_orders', 'C_paid_not_canceled',
             COUNT(DISTINCT CASE WHEN {win('approved_at', s, e)} AND order_status <> 'canceled' THEN order_id END) FROM b

      -- ACTIVE CUSTOMERS (exclude test accounts per contract) -----------------
      UNION ALL SELECT 'active_customers', 'A_any_order_created',
             COUNT(DISTINCT CASE WHEN {win('created_at', s, e)} AND is_test_account = 0 THEN customer_unique_id END) FROM b
      UNION ALL SELECT 'active_customers', 'B_paid_order_only',
             COUNT(DISTINCT CASE WHEN {win('approved_at', s, e)} AND is_test_account = 0 AND has_payment THEN customer_unique_id END) FROM b
      UNION ALL SELECT 'active_customers', 'C_delivered_only',
             COUNT(DISTINCT CASE WHEN {win('delivered_at', s, e)} AND is_test_account = 0 THEN customer_unique_id END) FROM b

      -- ON-TIME DELIVERY RATE (three genuinely distinct cohorts) --------------
      -- A: delivery-period cohort (orders delivered in the month)
      UNION ALL SELECT 'on_time_delivery_rate', 'A_delivery_period_cohort',
             AVG(CASE WHEN {win('delivered_at', s, e)}
                      THEN CASE WHEN delivered_at <= est_delivery_at THEN 1.0 ELSE 0 END END) FROM b
      -- B: promise cohort (orders promised in the month; delivered on/before promise)
      UNION ALL SELECT 'on_time_delivery_rate', 'B_promise_cohort',
             AVG(CASE WHEN {win('est_delivery_at', s, e)}
                      THEN CASE WHEN delivered_at IS NOT NULL AND delivered_at <= est_delivery_at THEN 1.0 ELSE 0 END END) FROM b
      -- C: creation cohort (orders created in the month that were eventually delivered)
      UNION ALL SELECT 'on_time_delivery_rate', 'C_creation_cohort',
             AVG(CASE WHEN {win('created_at', s, e)} AND delivered_at IS NOT NULL
                      THEN CASE WHEN delivered_at <= est_delivery_at THEN 1.0 ELSE 0 END END) FROM b
    )
    ORDER BY metric, "version";
    """
    return con.execute(q).df()


# ---------------------------------------------------------------- decomposition
def decompose_net_revenue(con, s, e):
    """Exact per-record decomposition of Net Revenue A (Finance canonical) vs
    B (Exec). Canonical A excludes canceled + test; B includes test and unpaid
    created orders and never deducts refunds. Returns (variance_row, causes, affected)."""
    b = con.execute("SELECT * FROM base").df()
    # Refund records at their own grain (NOT pre-aggregated to the order): each
    # refund is attributed to the month its own timestamp falls in.
    refunds_df = con.execute(
        "SELECT order_id, refund_amount, refund_created_at::TIMESTAMP AS refund_at FROM raw.refunds").df()
    js, je = pd.Timestamp(s), pd.Timestamp(e)

    def injune(ts):
        return pd.notna(ts) and js <= ts < je

    contribs = []  # (order_id, amt_A, amt_B, cause)
    for row in b.itertuples():
        canceled = row.order_status == "canceled"
        test = row.is_test_account == 1
        # A canonical eligibility
        a_ok = injune(row.approved_at) and (not canceled) and (not test) and row.has_payment
        amtA = row.gross_value if a_ok else 0.0
        # B exec eligibility (created basis, exclude canceled, includes test + unpaid)
        b_ok = injune(row.created_at) and (not canceled)
        amtB = row.gross_value if b_ok else 0.0
        if abs(amtA - amtB) > 1e-9:
            if test and b_ok:
                cause = "test_account_exclusion"          # A excludes test, B includes
            elif a_ok and not b_ok:
                cause = "date_basis_approval_vs_creation"  # approved in period, created outside
            elif b_ok and not a_ok:
                if not row.has_payment:
                    cause = "missing_or_failed_payment"    # created & unpaid, counted only by B
                elif not injune(row.approved_at):
                    cause = "date_basis_approval_vs_creation"
                else:
                    cause = "other_inclusion_difference"
            else:
                cause = "other_inclusion_difference"
            contribs.append((row.order_id, amtA, amtB, cause))

    # Refund contributions: A deducts each refund RECORD whose own timestamp is in
    # the period, on eligible (non-canceled, non-test) orders; B deducts none.
    elig = {row.order_id: (row.order_status != "canceled" and row.is_test_account == 0)
            for row in b.itertuples()}
    for rf in refunds_df.itertuples():
        if injune(rf.refund_at) and elig.get(rf.order_id, False):
            contribs.append((rf.order_id, -rf.refund_amount, 0.0, "refund_timing_treatment"))

    df = pd.DataFrame(contribs, columns=["order_id", "amt_A", "amt_B", "cause"])
    df["delta"] = df.amt_A - df.amt_B
    causes = (df.groupby("cause").agg(
        variance_contribution=("delta", "sum"),
        affected_records=("order_id", "nunique")).reset_index()
        .sort_values("variance_contribution"))

    versions = metric_versions(con, s, e)
    nr = versions[versions.metric == "net_revenue"].set_index("version").value
    total_A = float(nr["A_finance_canonical"])
    total_B = float(nr["B_exec_created_no_refund_deduct"])
    signed = total_A - total_B

    variance_row = {
        "metric": "net_revenue", "period": s[:7],
        "version_a": "A_finance_canonical", "version_b": "B_exec_created_no_refund_deduct",
        "value_a": round(total_A, 2), "value_b": round(total_B, 2),
        "signed_variance": round(signed, 2),
        "absolute_variance": round(abs(signed), 2),
        "percentage_variance": round(100 * signed / total_B, 3) if total_B else None,
        "record_count_diff": int(df.order_id.nunique()),
        "explained_by_causes": round(causes.variance_contribution.sum(), 2),
    }
    return variance_row, causes, df


# ---------------------------------------------------------------- materiality
def is_material(signed, base, spec):
    """Apply the metric's threshold_logic operator (OR/AND/ABSOLUTE_ONLY/
    PERCENTAGE_ONLY/ZERO_TOLERANCE) from the registry -- policy is data, not code."""
    a_hit = abs(signed) > spec["absolute_threshold"]
    p_hit = (abs(100 * signed / base) > spec["percentage_threshold"]) if base else False
    logic = str(spec.get("threshold_logic", "OR")).upper()
    if logic == "AND":
        return a_hit and p_hit
    if logic == "ABSOLUTE_ONLY":
        return a_hit
    if logic == "PERCENTAGE_ONLY":
        return p_hit
    if logic == "ZERO_TOLERANCE":
        return abs(signed) > 0
    return a_hit or p_hit


def agreement_timeseries(con, months, registry):
    """Net-revenue A vs B and completed-orders A vs B per month, with agreement
    status from the net_revenue materiality policy in the registry."""
    spec = registry["net_revenue"]
    rows = []
    for (s, e, label) in months:
        v = metric_versions(con, s, e)
        nr = v[v.metric == "net_revenue"].set_index("version").value
        co = v[v.metric == "completed_orders"].set_index("version").value
        a, b = float(nr["A_finance_canonical"]), float(nr["B_exec_created_no_refund_deduct"])
        signed = a - b
        pct = 100 * signed / b if b else 0
        status = "DISAGREE" if is_material(signed, b, spec) else "AGREE"
        rows.append({"period": label,
                     "net_revenue_finance": round(a, 2),
                     "net_revenue_exec": round(b, 2),
                     "net_revenue_signed_variance": round(signed, 2),
                     "net_revenue_absolute_variance": round(abs(signed), 2),
                     "net_revenue_pct_variance": round(pct, 3),
                     "completed_orders_ops": int(co["A_ops_delivered"]),
                     "completed_orders_product": int(co["B_product_created_not_canceled"]),
                     "agreement_status": status})
    return pd.DataFrame(rows)


def build_issues(con, s, e, period_label, registry, owners):
    """GENERIC reconciliation_issue generation: for every metric, compare the
    canonical version against each alternative, apply the metric's materiality
    policy, and open an issue for each material gap. No metric is special-cased."""
    v = metric_versions(con, s, e)
    issues = []
    for metric, spec in registry.items():
        canon = spec["approved_version"]
        sub = v[v.metric == metric].set_index("version").value
        if canon not in sub.index:
            continue
        cval = float(sub[canon])
        for alt in sub.index:
            if alt == canon:
                continue
            aval = float(sub[alt])
            signed = cval - aval
            if not is_material(signed, aval, spec):
                continue
            own = owners.get(spec["metric_id"], {})
            issues.append({
                "issue_id": f"REC-{period_label.replace('-', '')}-{spec['metric_id']}-{alt[:6]}",
                "metric_id": spec["metric_id"], "metric": metric, "period": period_label,
                "canonical_version": canon, "alternative_version": alt,
                "canonical_value": round(cval, 2), "alternative_value": round(aval, 2),
                "signed_variance": round(signed, 2), "absolute_variance": round(abs(signed), 2),
                "pct_variance": round(100 * signed / aval, 3) if aval else None,
                "materiality_status": "MATERIAL", "severity": spec["severity_level"],
                "owner": own.get("data_owner", ""), "approver": own.get("approver", ""),
                "status": "OPEN", "opened_date": f"{period_label}-05",
                "resolution": "", "closed_date": ""})
    return pd.DataFrame(issues)


def read_registry():
    path = os.path.join(SEEDS, "metric_registry.csv")
    reg = pd.read_csv(path)
    out = {}
    for _, r in reg.iterrows():
        out[r["metric_name"]] = {
            "metric_id": r["metric_id"],
            "approved_version": r["current_approved_version"],
            "absolute_threshold": float(r.get("absolute_threshold", 50000) or 50000),
            "percentage_threshold": float(r.get("percentage_threshold", 1.0) or 1.0),
            "threshold_logic": r.get("threshold_logic", "OR"),
            "severity_level": r.get("severity_level", "high"),
        }
    return out


def read_owners():
    path = os.path.join(SEEDS, "metric_owner.csv")
    if not os.path.exists(path):
        return {}
    own = pd.read_csv(path)
    return {r["metric_id"]: {"business_owner": r.get("business_owner", ""),
                             "data_owner": r.get("data_owner", ""),
                             "approver": r.get("approver", "")}
            for _, r in own.iterrows()}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period-start", default="2026-06-01")
    ap.add_argument("--period-end", default="2026-07-01")
    ap.add_argument("--timeseries", default="2026-04,2026-05,2026-06",
                    help="comma-separated YYYY-MM months for the agreement trend")
    args = ap.parse_args()
    s, e = args.period_start, args.period_end
    os.makedirs(OUT, exist_ok=True)

    run_id = audit.new_run_id()
    started = audit.now()
    log.info("reconciliation started", extra={"run_id": run_id, "period": f"{s}..{e}", "stage": "start"})
    try:
        _run(args, s, e, run_id, started)
    except Exception as ex:  # structured failure + audit, then re-raise
        log.exception("reconciliation failed", extra={"run_id": run_id, "stage": "error"})
        audit.record({"run_id": run_id, "started_at": started, "finished_at": audit.now(),
                      "actor": audit.actor(), "period_start": s, "period_end": e,
                      "status": "failed", "notes": str(ex)[:200]})
        raise


def _run(args, s, e, run_id, started):
    con = duckdb.connect(DB)
    load(con)
    registry = read_registry()
    owners = read_owners()
    source_rows = con.execute("SELECT COUNT(*) FROM base").fetchone()[0]

    versions = metric_versions(con, s, e)
    # Quantise money to cents so "agree to the cent" is exact vs dbt's DECIMAL(18,2),
    # and counts to integers. Rates keep full precision.
    disp = {r["metric_name"]: r["display_type"] for _, r in
            pd.read_csv(os.path.join(SEEDS, "metric_registry.csv")).iterrows()}

    def _q(row):
        d = disp.get(row.metric, "number")
        if d == "currency":
            return float(Decimal(str(row.value)).quantize(Decimal("0.01"), ROUND_HALF_UP))
        if d == "integer":
            return float(int(round(row.value)))
        return row.value
    versions["value"] = versions.apply(_q, axis=1)
    versions.to_csv(os.path.join(OUT, "metric_versions.csv"), index=False)

    vrow, causes, affected = decompose_net_revenue(con, s, e)
    pd.DataFrame([vrow]).to_csv(os.path.join(OUT, "net_revenue_variance.csv"), index=False)
    causes.to_csv(os.path.join(OUT, "net_revenue_decomposition.csv"), index=False)
    affected.to_csv(os.path.join(OUT, "affected_records.csv"), index=False)

    months = []
    for m in args.timeseries.split(","):
        y, mo = int(m[:4]), int(m[5:7])
        ms = f"{y}-{mo:02d}-01"
        me = f"{y + (mo // 12)}-{(mo % 12) + 1:02d}-01"
        months.append((ms, me, m))
    ts = agreement_timeseries(con, months, registry)
    ts.to_csv(os.path.join(OUT, "agreement_timeseries.csv"), index=False)
    issues_df = build_issues(con, s, e, s[:7], registry, owners)
    issues_df.to_csv(os.path.join(OUT, "reconciliation_issues.csv"), index=False)

    con.register("versions_df", versions)
    con.execute("CREATE OR REPLACE TABLE metric_reconciliation_result AS SELECT * FROM versions_df")

    print(f"\n=== 5 METRICS x 3 VERSIONS ({s} .. {e}) ===")
    print(versions.to_string(index=False))
    print("\n=== NET REVENUE: A (Finance canonical) vs B (Exec) ===")
    for k, v in vrow.items():
        print(f"  {k:22s}: {v}")
    print("\n=== VARIANCE DECOMPOSITION (causes sum to signed_variance) ===")
    print(causes.to_string(index=False))

    explained = causes.variance_contribution.sum()
    diff = abs(explained - vrow["signed_variance"])
    pct = 100 * explained / vrow["signed_variance"] if vrow["signed_variance"] else 100
    print(f"\n  Signed variance         : {vrow['signed_variance']:.2f}")
    print(f"  Sum of named causes     : {explained:.2f}")
    print(f"  Variance explained      : {pct:.2f}%")
    assert diff < 0.01, f"Decomposition failed to reconcile! residual={diff}"
    print("  RECONCILIATION CHECK    : PASSED (100% explained)")
    con.close()

    audit.record({"run_id": run_id, "started_at": started, "finished_at": audit.now(),
                  "actor": audit.actor(), "scenario": os.getenv("SCENARIO", "stress"),
                  "period_start": s, "period_end": e, "source_rows": int(source_rows),
                  "status": "success", "variance_explained_pct": round(pct, 2),
                  "issues_opened": int(len(issues_df)), "notes": "ok"})
    log.info("reconciliation success", extra={"run_id": run_id, "stage": "done",
             "metric": "net_revenue"})


if __name__ == "__main__":
    main()
