# Metric Ownership & Approval

Governance behaviour, not just metadata. Personas below are **simulated** for the
demonstration. Source of truth: `dbt/metric_governance/seeds/metric_owner.csv` and
`metric_registry.csv`.

| KPI | Business owner | Data owner | Approver | Canonical version | Effective |
|-----|----------------|-----------|----------|-------------------|-----------|
| Net revenue | Finance Director | Finance Analytics Lead | CFO | `A_finance_canonical` (v2.1) | 2026-07-01 |
| Gross revenue | Finance Director | Finance Analytics Lead | Finance Director | `B_approval_basis` (v1.0) | 2026-07-01 |
| Completed orders | Head of Operations | Ops Analytics Lead | Head of Operations | `A_ops_delivered` (v1.2) | 2026-07-01 |
| Active customers | Product Manager | Product Analytics Lead | Product Manager | `B_paid_order_only` (v1.0) | 2026-07-01 |
| On-time delivery rate | Head of Operations | Ops Analytics Lead | Head of Operations | `A_delivery_period_cohort` (v1.1) | 2026-07-01 |

## Governance rules (from the decision log)
- **Who approves a definition:** the business owner proposes; the named approver signs off
  (CFO for financial metrics). Recorded in `metric_change_log.csv`.
- **When teams disagree:** one approved canonical version is adopted; alternatives are retained
  and labelled, never deleted (decision D10).
- **Who closes a reconciliation issue:** the metric's data owner investigates; the approver
  confirms resolution before an issue is closed.
- **Definition changes:** logged with previous/new version, requester, reason, approval and
  effective dates, and expected impact (`metric_change_log.csv`).
