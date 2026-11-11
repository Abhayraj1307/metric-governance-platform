# Metric Reconciliation & KPI Governance Platform

[![CI](https://github.com/Abhayraj1307/metric-governance-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Abhayraj1307/metric-governance-platform/actions/workflows/ci.yml)

A **portfolio-scale prototype** of a KPI reconciliation and governance system. It reproduces
the competing versions of important metrics, explains *why* they differ by attributing **100%
of the calculated variance** between two documented definitions to named record-level
business-rule differences, establishes one approved definition per metric, and monitors whether
reports agree over time.

Built on **DuckDB + dbt + Python** with a **FastAPI** service, a **Streamlit** dashboard, and a
**Power BI** export layer. It ships **production-style** operational layers (containerisation,
Postgres target, structured logging, audit trail, config/secrets, SLA gate, scheduled pipeline).
It is a demonstration on synthetic data — **not** claimed to be production-grade (no real
production load, security review, or operational monitoring). See `docs/production_architecture.md`,
`docs/known_limitations.md`, and `governance/assumptions.md`.

## Demo and verified results

[Executive dashboard](docs/screenshots/page1_executive.png) · [Variance drill-down](docs/screenshots/page3_decomposition.png) · [Business requirements](docs/brd.md) · [Demo runbook](docs/DEMO_RUNBOOK.md)

![Executive KPI confidence dashboard](docs/screenshots/page1_executive.png)

| Validation on synthetic data | Evidence |
| --- | --- |
| 15 of 15 definitions matched between Python and dbt | [Parity report](evidence/parity_report.txt) |
| 69 of 69 dbt nodes passed: 25 models, 4 seeds, 40 tests | [Build log](evidence/dbt_build.txt) |
| 20 Python tests passed | [Test report](evidence/test_report.txt) |

## Operational layers (production-style)
```bash
make api        # FastAPI analytical service  → http://localhost:8000/docs
make sla        # SLA + data-freshness gate (non-zero exit on breach)
make export     # Power BI star-schema export → bi/powerbi/star_schema/
docker compose up   # Postgres + API stack (secrets via .env; see .env.example)
```
| Concern | Where |
|---------|-------|
| Serving API | `api/main.py` (health, metrics, versions, variance, decomposition, agreement, issues) |
| Config / secrets | `ops/config.py` (12-factor env), `.env.example` — no hard-coded secrets |
| Structured logging | `ops/logging_config.py` (JSON lines) |
| Audit trail | `ops/audit.py` → `data/out/audit_log.csv` (who ran what, when, outcome) |
| Warehouse target | DuckDB (dev/CI) or PostgreSQL (`dbt --target prod`, `docker compose`) |
| Reliability | `scripts/sla_checks.py` freshness/integrity/parity/governance gate |
| Packaging | `Dockerfile`, `docker-compose.yml` (Postgres + API) |
| Scheduling | `.github/workflows/scheduled.yml` (daily cron → run → SLA gate) |
| BI | Streamlit (`bi/streamlit_app.py`) + Power BI (`bi/powerbi/`, star schema + DAX) |

## Status
| Component | State |
|-----------|-------|
| Python reconciliation engine + record-level decomposition | complete (asserts 100% of variance attributed) |
| dbt project: sources → staging → facts/dims/intermediate → 5 metrics × 3 versions → governance | complete (`dbt build`: 69 nodes = 25 models + 4 seeds + 40 tests, all pass locally) |
| Python ↔ dbt parity (strict: exact quantised-cents, 15/15, no tolerance) | complete (`scripts/check_parity.py`) |
| Deterministic + edge-case tests, all 5 metrics (`pytest`) | complete (20 tests) |
| 5-page Streamlit dashboard (formatting/issues data-driven) | complete |
| GitHub Actions CI (generate → test → reconcile → dbt build → parity) | configured — status visible via the CI badge once the repo is pushed |
| Dashboard screenshots | [Five pages available](docs/screenshots/) |

## The problem it solves
Three teams reported three different "net revenue" figures and two different "completed order"
counts — each correct under its own unstated rules. This platform makes those rules explicit,
quantifies each rule's dollar impact, and picks a defended canon.

## Quick start
```bash
make setup       # install deps (duckdb, pandas, dbt-duckdb, streamlit, pytest)
make data        # generate synthetic Olist-shaped data (simulated fields are labelled)
make test        # pytest: deterministic fixture + generator edge-case coverage
make reconcile   # 5 metrics x 3 versions + variance decomposition (asserts 100%)
make dbt         # dbt build: models + seeds + 40 tests, with period vars
make parity      # assert Python == dbt for all 15 versions
make dashboard   # launch the Streamlit governance dashboard
# or run the whole chain:  make all
```
No API key or external service is required — everything runs locally.

> DuckDB writes its file to `$GOV_DUCKDB` (default `/tmp/governance.duckdb`) to avoid WAL
> issues on synced folders. The reporting period is configurable:
> `python scripts/run_reconciliation.py --period-start 2026-05-01 --period-end 2026-06-01`
> and for dbt: `dbt build --vars '{"period_start":"2026-05-01","period_end":"2026-06-01"}'`.

## What's inside
| Path | Contents |
|------|----------|
| `scripts/generate_synthetic_data.py` | Synthetic multi-table dataset (Apr–Jun 2026) with edge cases baked in |
| `scripts/run_reconciliation.py` | Reconciliation engine + exact variance decomposition + dynamic issue table |
| `scripts/check_parity.py` | Asserts the dbt models equal the Python engine (15/15) |
| `dbt/metric_governance/` | Sources → staging → facts/dims/intermediate → 5 metric models → governance + 40 tests |
| `tests/` | Deterministic regression fixture with hand-computed expected values + generator coverage |
| `governance/metric_registry.yml` · `contracts/` · `decision_log.md` · `assumptions.md` | Governance layer |
| `docs/` | BRD, data dictionary, reconciliation report, executive memo, architecture, build plan |
| `bi/streamlit_app.py` | 5-page governance dashboard (formatting, materiality, issues all data-driven) |
| `.github/workflows/ci.yml` | CI: generate → test → reconcile → dbt build → parity |

## Core metrics × competing definitions
Net revenue, gross revenue, completed orders, active customers, on-time delivery rate —
each with **three** competing definitions (15 total). The canonical version of each matches
its metric contract exactly. See `docs/reconciliation_report.md` for the numbers.

## Reconciliation guarantee
Every competing version is a sum of per-record signed contributions; "causes" are a grouping
of those same contributions by *why* two versions disagree on a record. Grouping exact deltas
always reconciles — the engine `assert`s the residual is < $0.01, and a deterministic test
(`tests/test_reconciliation.py`) pins the exact expected decomposition on a tiny known dataset.
This attributes 100% of the *calculated* variance between two documented definitions; it is not
a claim to have discovered a real-world root cause (the data is synthetic). Money is handled at
2-decimal (cent) precision — `DECIMAL(18,2)` in dbt, rounded in Python — and refunds are
attributed at the individual refund-record grain, so a later-month refund lands in its own month.

## Consistency (contract = SQL = dbt = docs)
The canonical Net Revenue excludes canceled orders, test accounts and failed payments and
deducts refunds in the refund month — and dbt tests
(`assert_no_test_accounts_in_approved_population`, `assert_no_canceled_in_approved_population`)
fail if the implementation ever drifts from that contract.

## Dashboard
Five pages: (1) executive confidence, (2) definition comparison over time, (3) variance
decomposition with a plain-English explanation, (4) record-level investigation, (5) metric
governance. Number formatting (currency/integer/percentage), materiality thresholds, and the
open-issue list are read from the registry and `reconciliation_issues.csv` — nothing is
hardcoded. To capture screenshots, run `make dashboard` and open `http://localhost:8501`.

## Data
Synthetic by default so the pipeline runs with no downloads. To use the real
[Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
drop the CSVs in `data/synthetic/` with matching names (create a simulated refunds table —
Olist has no refund detail; keep the `source='SIMULATED'` label). See `governance/assumptions.md`.
