# Development Notes

Internal changelog (not a portfolio artifact). Tracks how the project was built and hardened.

## Build
- Designed dimensional + governance model; synthetic Olist-shaped generator with edge cases.
- Python reconciliation engine with exact record-level variance decomposition (asserts 100%).
- dbt project, governance registry/contracts/decision log, 5-page Streamlit dashboard.

## Post-review hardening (addressing enterprise review)
Correctness:
- Net Revenue canon now excludes canceled orders + test accounts + failed payments (Option A);
  contract, SQL, and dbt all agree. Added a materialised canonical population + dbt tests that
  fail if a test account or canceled order ever enters it.
- Removed the `* 0` no-op; C_analyst now deducts returns (full refunds) for real.
- Split `signed_variance` / `absolute_variance` / `percentage_variance`.
- Replaced the two near-identical on-time defs with three genuinely distinct cohorts
  (delivery-period, promise, creation).

dbt:
- Added gross_revenue, active_customers, on_time_delivery_rate models (now 5 metrics x 3).
- Completed `metric_version` seed to all 15 versions.
- Staging now reads through `{{ source('raw', ...) }}` via dbt-duckdb external_location.
- Governance + relationship + singular tests; `dbt build` = 69 nodes (25 models + 4 seeds + 40 tests) pass locally.
- `scripts/check_parity.py` proves Python == dbt for all 15 versions (runs in CI).

Polish:
- Parameterized reporting period (Python `--period-*`, dbt vars).
- Dynamic `reconciliation_issues.csv` drives the dashboard's open-issue list (no hardcoded text).
- Materiality + display/unit metadata in the registry; negative currency formatting; plain-
  English variance explanation.
- Deterministic pytest fixture with hand-computed expected values; generator edge-case tests.
- GitHub Actions CI; `governance/assumptions.md`; README status table.

## Known remaining (nice-to-have, not blocking)
- Screenshots + demo video (run `make dashboard`, then capture).
- Close-calendar snapshots for the T+5 restatement workflow (documented, not automated).
- Payment-vs-item-value reconciliation as an additional financial check.
