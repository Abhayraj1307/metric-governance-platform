# Build Plan (3 weeks)

Status legend: [x] done in this repo · [ ] not yet done

## Week 1 — Model & foundations
- [x] Understand dataset; choose Olist-shaped schema
- [x] Design dimensional model (facts, dims, governance tables)
- [x] Synthetic data generator with edge cases baked in
- [x] DuckDB load + staging models (via dbt `source()`)
- [x] SQL metric calculations (5 metrics × 3 versions)
- [ ] Wire real Olist CSVs as an alternative source (optional)

## Week 2 — Competing definitions, variance, tests
- [x] Implement 3 competing definitions per metric (15 total, Python + dbt, parity-checked)
- [x] Signed + absolute + % variance + record/customer/order counts
- [x] Variance decomposition into named causes (attributes 100% of the calculated variance)
- [x] Governance seeds: registry, versions, owners, change log
- [x] dbt tests (keys, versions, relationships, population guards, singular governance tests)
- [x] Decision log (11 decisions)
- [ ] Add Great Expectations suite (optional data-quality layer — dbt tests cover DQ for now)

## Week 3 — Dashboard, contracts, delivery
- [x] Streamlit dashboard (5 pages, data-driven formatting + issues)
- [x] Five plain-language metric contracts
- [x] Reconciliation report + executive memo + BRD + data dictionary + assumptions + known limitations
- [x] Deterministic regression tests (exact values, all 5 metrics) + generator edge-case tests
- [x] GitHub Actions CI (`.github/workflows/ci.yml`) running generate → test → reconcile → dbt build → parity
- [ ] Record demo video, capture dashboard screenshots, write one-page case study
- [ ] Push to GitHub and confirm the CI badge is green

## Acceptance criteria mapping
| Criterion | Where satisfied |
|-----------|-----------------|
| 5 metrics documented | governance/contracts + metric_registry.yml |
| ≥3 implementations each | metric models + run_reconciliation.py |
| Variance by period | metric_variance model / net_revenue_variance.csv |
| Trace to specific records | affected_records.csv, dashboard page 4 |
| Named causes | net_revenue_decomposition.csv, dashboard page 3 |
| One defended canon | decision_log.md + contracts |
| Nontechnical-readable | metric contracts |
| Rerunnable on new data | `make all` / dbt build |
| Assumptions documented | data_dictionary.md + generator comments |
