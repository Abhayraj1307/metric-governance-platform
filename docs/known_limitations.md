# Known Limitations

An honest scope statement. This is a **portfolio-scale prototype**, not a production platform.

## What it is
A metric-definition registry, a reconciliation + variance-decomposition engine, and a read-only
dashboard, over a synthetic dataset. Metric values are computed in dbt and in Python and proven
equal (15/15) by a strict parity check.

## What it is NOT (deliberately out of scope)
| Area | Status |
|------|--------|
| Authentication / authorization / RBAC | not implemented |
| Approval workflow with persistence (assign / comment / resolve / reopen / audit trail) | not implemented — `reconciliation_issues.csv` is generated read-only output, not a workflow store |
| Data catalog / lineage integration | not implemented |
| Close-period snapshots / restatement automation | documented policy (T+5), not automated with versioned snapshots |
| Time-zone conversion | registry names `America/Sao_Paulo`; timestamps are treated as naive local time — the rule is documented, not enforced in code |
| Secret management, observability, alerting, retries | not implemented |
| Real data-quality suite (Great Expectations) | optional extra; dbt tests are the implemented DQ layer |

## Known modelling simplifications
- **Gross value = item price + freight** from `order_items`; it is *not* reconciled against the
  `payments` table. A production Net/Gross Revenue would compare item gross vs approved-payment
  total and expose the difference. (A payment-vs-item reconciliation model is a planned addition.)
- **Two calculation engines (Python + dbt).** Both compute the 15 versions; parity is enforced by
  a strict check in CI. The cleaner long-term design is dbt as the sole calculation source with
  Python querying dbt outputs for decomposition — noted, not yet done.
- **Row-wise Python decomposition** (`itertuples`) is fine at this scale (tens of thousands of
  orders) but would be pushed into SQL/vectorized form for tens of millions.
- **Synthetic generator emits one refund per order**; the engine nevertheless handles multiple
  refunds across months correctly, which is proven by `tests/test_reconciliation.py`
  (`test_refund_month_split_is_correct`).

## Honest one-line description
> A portfolio-scale KPI reconciliation and governance prototype with competing metric
> definitions, record-level variance attribution, dbt/Python parity, automated tests, and a
> Streamlit dashboard — on synthetic data.
