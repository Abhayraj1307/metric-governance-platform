# Deliverable Index — traceability

Every claim in the client report traces to an artifact below. Personas are simulated and
labelled as such.

| # | Deliverable | Location | Status | Evidence |
|---|-------------|----------|--------|----------|
| 1 | Source code (engine + dbt + tests) | `scripts/`, `dbt/`, `tests/` | Complete | runs green in CI |
| 2 | README | `README.md` | Complete | — |
| 3 | Architecture diagram | `docs/architecture.md`, `docs/architecture.png` | Complete | — |
| 4 | Data model (facts / dims / governance) | `dbt/.../models`, `docs/data_dictionary.md` | Complete | dbt build |
| 5 | Metric registry | `dbt/.../seeds/metric_registry.csv` | Complete | — |
| 6 | Five metric contracts | `governance/contracts/` | Complete | — |
| 7 | Decision log (11 decisions) | `governance/decision_log.md` | Complete | — |
| 8 | Ownership & approvals | `governance/ownership.md`, `seeds/metric_owner.csv` | Complete | — |
| 9 | Assumptions & known limitations | `governance/assumptions.md`, `docs/known_limitations.md` | Complete | — |
| 10 | Test report | `evidence/test_report.txt` | 15 passed | pytest -v |
| 11 | dbt build output | `evidence/dbt_build.txt` | 69 PASS / 0 ERROR | dbt |
| 12 | Parity report | `evidence/parity_report.txt` | 15/15 | check_parity |
| 13 | Reconciliation outputs | `evidence/outputs/*.csv` | Complete | run_reconciliation |
| 14 | Materiality demonstration | `evidence/materiality_demonstration.md` | Complete | real run |
| 15 | Second (governed) scenario | `evidence/scenario_governed_*.{txt,csv}` | Complete | run_reconciliation |
| 16 | Build manifest | `evidence/BUILD_MANIFEST.md` | Complete | — |
| 17 | Dashboard screenshots | `docs/screenshots/` | Complete | rendered |
| 18 | CI workflow | `.github/workflows/ci.yml` | Complete | badge on push |
| 19 | Client report | `docs/CLIENT_REPORT.md` (+ PDF) | Complete | — |
| 20 | Demo runbook | `docs/DEMO_RUNBOOK.md` | Complete | — |
| 21 | Presentation deck | `KPI_Governance_Deck.pptx` | Complete | — |
| 22 | Release manifest | `RELEASE_MANIFEST.md` | Complete | — |
