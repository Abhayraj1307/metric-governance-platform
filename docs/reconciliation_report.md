# Reconciliation Report

> Figures are from a **representative pipeline run** (`--seed 42 --orders 60000`,
> window Apr–Jun 2026), produced entirely by `scripts/run_reconciliation.py` and
> verified equal to the dbt models by `scripts/check_parity.py`. No numbers are
> invented. Re-run `make all`; absolute values scale with `--orders`.

## 1. Five metrics × three competing definitions (June 2026)

| Metric | Version A | Version B | Version C |
|--------|-----------|-----------|-----------|
| Net revenue | A_finance_canonical: **$22,526,703** | B_exec_created_no_refund_deduct: **$25,885,980** | C_analyst_delivered_only: $16,847,070 |
| Gross revenue | A_created_basis: $28,059,310 | B_approval_basis: $26,556,300 | C_delivered_basis: $17,732,490 |
| Completed orders | A_ops_delivered: **14,373** | B_product_created_not_canceled: **20,678** | C_paid_not_canceled: 19,557 |
| Active customers | A_any_order_created: 11,484 | B_paid_order_only: 11,211 | C_delivered_only: 9,115 |
| On-time delivery rate | A_delivery_period_cohort: 58.2% | B_promise_cohort: 38.7% | C_creation_cohort: 57.4% |

The canonical Net Revenue (**A_finance_canonical**) excludes canceled orders, test
accounts and failed payments, and deducts refunds in the refund month — exactly as the
metric contract states. The three on-time cohorts answer genuinely different operational
questions and therefore differ materially.

## 2. Net Revenue variance — A (Finance canonical) vs B (Exec), June 2026

| Field | Value |
|-------|-------|
| Value A (Finance) | $22,526,703.40 |
| Value B (Exec) | $25,885,980.12 |
| Signed variance | **−$3,359,276.72** |
| Absolute variance | $3,359,276.72 |
| Percentage variance | −12.977% |
| Records involved | 3,795 |

## 3. Variance decomposition (sums to 100% of the signed variance)

| Cause | Variance contribution | Affected records |
|-------|----------------------:|-----------------:|
| Refund timing (Finance deducts month refunds; Exec deducts none) | −$1,592,281.17 | 1,565 |
| Missing / failed payment (Exec counts created orders never paid) | −$1,309,580.06 | 1,031 |
| Test-account exclusion (Finance excludes; Exec includes) | −$324,301.83 | 247 |
| Date basis (approval vs creation across month boundary) | −$133,113.66 | 998 |
| **Total explained** | **−$3,359,276.72** | |

**Reconciliation check: PASSED — 100% attributed to named causes** (engine asserts
residual < $0.01). Note there is no "canceled-order" cause: both definitions exclude
canceled orders, consistent with the approved contract.

## 4. Agreement over time (Apr–Jun 2026)

| Period | Net rev (Finance) | Net rev (Exec) | Signed variance | % variance | Status |
|--------|------------------:|---------------:|----------------:|-----------:|--------|
| 2026-04 | $17,947,824 | $20,345,709 | −$2,397,885 | −11.786% | DISAGREE |
| 2026-05 | $19,058,348 | $21,858,783 | −$2,800,435 | −12.811% | DISAGREE |
| 2026-06 | $22,526,703 | $25,885,980 | −$3,359,277 | −12.977% | DISAGREE |

Agreement status is computed from per-metric materiality thresholds in the registry
(net revenue: >1% or >$50,000). All three months breach threshold — a systematic
definition gap, not noise.

## 5. Record-level evidence
`data/out/affected_records.csv` lists every order and its signed contribution to each
cause, so any line above drills to the underlying orders (dashboard page 4).

## 6. Python ↔ dbt parity
`scripts/check_parity.py` confirms all 15 metric versions computed by the Python engine
equal the dbt models to the cent (15/15). The two implementations do not diverge.

## 7. Recommended canon
Adopt **A_finance_canonical (v2.1)** as Net Revenue: it recognises revenue when cash is
contractually earned, excludes non-revenue populations (canceled, test, failed), and
reverses refunds in the period they occur. The Exec figure overstates primarily because
it never deducts refunds, includes unpaid created orders, and counts test accounts.
