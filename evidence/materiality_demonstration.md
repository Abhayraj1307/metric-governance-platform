# Materiality Demonstration — the platform is not just catching an obvious break

A fair challenge to any reconciliation demo is: "of course it flags a 13% gap — you
built an enormous one." This note shows the materiality engine **discriminates near its
thresholds**, using values straight from the latest run (`evidence/outputs/`).

Materiality policy is stored per metric in the registry (`absolute_threshold`,
`percentage_threshold`, `threshold_logic`) — it is data, not hard-coded.

## Same run, opposite outcomes

| Comparison | Gap | Threshold policy | Engine outcome |
|------------|----:|------------------|----------------|
| active_customers · canonical vs `A_any_order_created` | **2.4%** | OR (>1% or >300) | **Issue OPENED (material)** |
| on_time_delivery_rate · canonical vs `C_creation_cohort` | **1.4%** | PERCENTAGE_ONLY (>2%) | **No issue (immaterial)** |

The engine opens an issue for the 2.4% active-customer difference but stays silent on the
1.4% on-time difference — because each metric carries its own threshold and operator. A
1.4% gap under a 2% percentage-only rule is correctly treated as noise; a 2.4% gap under a
1%-or-$300 rule is correctly escalated.

## Second scenario (governed month)

Running `--scenario governed` (fewer refunds, fewer test accounts, fewer unpaid/canceled
orders) reduces the headline net-revenue gap from ~13% to ~6.7%. It stays material because
the Executive definition structurally never deducts refunds and counts unpaid orders — which
is exactly the governance point: the gap is a *definition* effect, not a data-volume effect,
and no amount of clean data makes two different definitions agree. See
`evidence/scenario_governed_run.txt`.

## Why this matters
The platform's value is not "detect a big number." It is: apply an auditable, per-metric
materiality policy consistently, escalate only what breaches it, and attribute every material
gap to record-level causes.
