"""
Deterministic regression tests for the reconciliation engine.

A tiny hand-constructed dataset with KNOWN expected outputs for ALL FIVE metrics
(and all 15 versions), plus a multi-refund-across-months case that guards the
refund-month aggregation fix.

Dataset (June 2026 window):
  O1 normal   gross 100, created+approved+delivered June, not test
  O2 canceled gross 200, created+approved June, status canceled
  O3 test     gross 300, created+approved+delivered June, is_test_account=1
  O4 no-pay   gross 400, created June, no approved payment (failed/missing)
  O5 refund   gross 500, created+approved+delivered June; refund $150 in JUNE and $30 in JULY

Net Revenue:
  A_finance_canonical = 100 + 500 - 150(June only)          = 450   (NOT 420 -> July $30 excluded)
  B_exec              = 100 + 300 + 400 + 500                = 1300
  C_delivered_only    = 100 + 500 (O3 test excl)             = 600   (partial refunds, no return deduction)
Decomposition A-B = -850: test -300, failed/missing -400, refund_timing -150 (June record only).
Gross:     A_created 1200 (100+200+400+500) · B_approval 800 (100+200+500) · C_delivered 600
Completed: A_delivered 3 (O1,O3,O5) · B_created 4 (O1,O3,O4,O5) · C_paid 3 (O1,O3,O5)
Active:    A_created 4 (U1,U2,U4,U5) · B_paid 3 (U1,U2,U5) · C_delivered 2 (U1,U5)  [test excluded]
On-time:   A_delivery_period 1.0 · B_promise 0.6 (3 on-time / 5 promised) · C_creation 1.0
"""
from __future__ import annotations
import os
import sys

import duckdb
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import run_reconciliation as rr  # noqa: E402

S, E = "2026-06-01", "2026-07-01"


def build_con():
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA raw")
    con.execute("""
        CREATE TABLE base (
          order_id VARCHAR, customer_id VARCHAR, order_status VARCHAR,
          created_at TIMESTAMP, approved_at TIMESTAMP, delivered_at TIMESTAMP,
          est_delivery_at TIMESTAMP, gross_value DOUBLE, customer_unique_id VARCHAR,
          is_test_account INTEGER, has_payment BOOLEAN);
    """)
    rows = [
        ("O1", "C1", "delivered", "2026-06-05", "2026-06-06", "2026-06-10", "2026-06-12", 100, "U1", 0, True),
        ("O2", "C2", "canceled",  "2026-06-05", "2026-06-06", None,         "2026-06-12", 200, "U2", 0, True),
        ("O3", "C3", "delivered", "2026-06-05", "2026-06-06", "2026-06-10", "2026-06-12", 300, "U3", 1, True),
        ("O4", "C4", "processing","2026-06-05", None,         None,         "2026-06-12", 400, "U4", 0, False),
        ("O5", "C5", "delivered", "2026-06-05", "2026-06-06", "2026-06-10", "2026-06-12", 500, "U5", 0, True),
    ]
    con.executemany("INSERT INTO base VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.execute("""CREATE TABLE raw.refunds (
        order_id VARCHAR, refund_amount DOUBLE, is_full_refund INTEGER,
        refund_created_at VARCHAR, source VARCHAR)""")
    # O5: $150 in June (in-period) and $30 in July (out-of-period) -> only $150 deducted
    con.executemany("INSERT INTO raw.refunds VALUES (?,?,?,?,?)", [
        ("O5", 150, 0, "2026-06-20", "SIMULATED"),
        ("O5", 30, 0, "2026-07-05", "SIMULATED"),
    ])
    return con


def versions():
    return rr.metric_versions(build_con(), S, E).set_index(["metric", "version"]).value


def con_with_refunds(refund_rows):
    """A minimal single-order fixture (O5-like, gross 500, June) plus custom refunds."""
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA raw")
    con.execute("""CREATE TABLE base (order_id VARCHAR, customer_id VARCHAR, order_status VARCHAR,
        created_at TIMESTAMP, approved_at TIMESTAMP, delivered_at TIMESTAMP, est_delivery_at TIMESTAMP,
        gross_value DOUBLE, customer_unique_id VARCHAR, is_test_account INTEGER, has_payment BOOLEAN)""")
    con.execute("""INSERT INTO base VALUES ('O5','C5','delivered','2026-06-05','2026-06-06',
        '2026-06-10','2026-06-12',500,'U5',0,TRUE)""")
    con.execute("""CREATE TABLE raw.refunds (order_id VARCHAR, refund_amount DOUBLE,
        is_full_refund INTEGER, refund_created_at VARCHAR, source VARCHAR)""")
    if refund_rows:
        con.executemany("INSERT INTO raw.refunds VALUES (?,?,?,?,?)", refund_rows)
    return con


def test_net_revenue_values():
    v = versions()
    assert v[("net_revenue", "A_finance_canonical")] == pytest.approx(450.0)
    assert v[("net_revenue", "B_exec_created_no_refund_deduct")] == pytest.approx(1300.0)
    assert v[("net_revenue", "C_analyst_delivered_only")] == pytest.approx(600.0)


def test_gross_revenue_values():
    v = versions()
    assert v[("gross_revenue", "A_created_basis")] == pytest.approx(1200.0)
    assert v[("gross_revenue", "B_approval_basis")] == pytest.approx(800.0)
    assert v[("gross_revenue", "C_delivered_basis")] == pytest.approx(600.0)


def test_completed_orders_values():
    v = versions()
    assert v[("completed_orders", "A_ops_delivered")] == 3
    assert v[("completed_orders", "B_product_created_not_canceled")] == 4
    assert v[("completed_orders", "C_paid_not_canceled")] == 3


def test_active_customers_values():
    v = versions()
    assert v[("active_customers", "A_any_order_created")] == 4
    assert v[("active_customers", "B_paid_order_only")] == 3
    assert v[("active_customers", "C_delivered_only")] == 2


def test_on_time_delivery_rate_values_are_distinct():
    v = versions()
    a = v[("on_time_delivery_rate", "A_delivery_period_cohort")]
    b = v[("on_time_delivery_rate", "B_promise_cohort")]
    c = v[("on_time_delivery_rate", "C_creation_cohort")]
    assert a == pytest.approx(1.0)
    assert b == pytest.approx(0.6)   # 3 on-time of 5 promised in June
    assert c == pytest.approx(1.0)
    assert b != a                    # cohorts are genuinely different, not just renamed


def test_refund_month_split_is_correct():
    """The July $30 refund on O5 must NOT be deducted in June (guards MIN-date bug)."""
    vrow, causes, _ = rr.decompose_net_revenue(build_con(), S, E)
    cmap = dict(zip(causes.cause, causes.variance_contribution))
    assert cmap["refund_timing_treatment"] == pytest.approx(-150.0)  # not -180
    assert vrow["signed_variance"] == pytest.approx(-850.0)
    assert causes.variance_contribution.sum() == pytest.approx(vrow["signed_variance"])


def test_decomposition_causes_exact():
    _, causes, _ = rr.decompose_net_revenue(build_con(), S, E)
    cmap = dict(zip(causes.cause, causes.variance_contribution))
    assert cmap["test_account_exclusion"] == pytest.approx(-300.0)
    assert cmap["missing_or_failed_payment"] == pytest.approx(-400.0)
    assert cmap["refund_timing_treatment"] == pytest.approx(-150.0)


def test_canonical_excludes_test_and_canceled():
    v = versions()
    assert v[("net_revenue", "A_finance_canonical")] == pytest.approx(450.0)  # no O2/O3/O4


# ---- additional edge-case coverage (reviewer-requested) --------------------
def _nr_a(con):
    v = rr.metric_versions(con, S, E).set_index(["metric", "version"]).value
    return float(v[("net_revenue", "A_finance_canonical")])


def test_two_refunds_same_month_both_deducted():
    # $100 + $50 both in June -> canonical = 500 - 150 = 350 (both deducted)
    con = con_with_refunds([("O5", 100, 0, "2026-06-08", "SIMULATED"),
                            ("O5", 50, 0, "2026-06-20", "SIMULATED")])
    assert _nr_a(con) == pytest.approx(350.0)


def test_refund_split_across_months():
    # $100 June + $80 July -> only June $100 deducted -> 400
    con = con_with_refunds([("O5", 100, 0, "2026-06-08", "SIMULATED"),
                            ("O5", 80, 0, "2026-07-03", "SIMULATED")])
    assert _nr_a(con) == pytest.approx(400.0)


def test_refund_larger_than_order_value():
    # documents behaviour: an over-refund ($600 on a $500 order) deducts the full refund
    con = con_with_refunds([("O5", 600, 1, "2026-06-08", "SIMULATED")])
    assert _nr_a(con) == pytest.approx(-100.0)


def test_empty_reporting_period_does_not_crash():
    con = con_with_refunds([])
    v = rr.metric_versions(con, "2027-01-01", "2027-02-01").set_index(["metric", "version"]).value
    a = v[("net_revenue", "A_finance_canonical")]
    assert a is None or pd.isna(a) or a == 0


def test_negative_order_value_flows_through():
    con = con_with_refunds([])
    con.execute("""INSERT INTO base VALUES ('O9','C9','delivered','2026-06-05','2026-06-06',
        '2026-06-10','2026-06-12',-40,'U9',0,TRUE)""")
    # canonical = 500 (O5) + (-40) (O9) = 460, no refunds
    assert _nr_a(con) == pytest.approx(460.0)
