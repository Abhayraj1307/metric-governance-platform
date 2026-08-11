# Production-Style Architecture (MetricOps)

> This describes a **production-style architecture** — the operational layers a real
> deployment needs. It has not been run under production load, security review, or
> operational monitoring, so it is not claimed to be "production-grade." See
> `docs/known_limitations.md`.

## System diagram
```text
 Source systems (CRM / Billing / Orders / Ops)        [synthetic generator stands in]
                     │
                     ▼
             Warehouse  ──  DuckDB (dev/CI)  |  PostgreSQL (prod, via dbt target=prod)
                     │
                     ▼
                    dbt
        ┌────────────┴─────────────┐
        │                          │
   data-quality tests         metric layer (5 KPIs × 3 versions)
        │                          │
        └────────────┬─────────────┘
                     ▼
        Reconciliation & decomposition engine (Python)      ── independent control
                     │  (parity-checked vs dbt, exact cents)
                     ▼
   Governance artifacts:  metric registry · versions · owners · change log
   Outputs:  metric_versions · variance · decomposition · agreement · issues · audit_log
                     │
        ┌────────────┼───────────────────────────┐
        ▼            ▼                            ▼
   FastAPI API   SLA / freshness gate       BI layer
   (/metrics,    (fails loudly,             ├─ Streamlit (interactive)
    /variance,    alerts scheduler)         └─ Power BI (executive, star schema + DAX)
    /issues …)
```

## Layers (and where they live)
| Layer | Implementation |
|-------|----------------|
| Business | BRD, metric contracts, decision log, ownership, acceptance criteria (`governance/`, `docs/`) |
| Data | synthetic generator → raw → dbt staging → facts/dims/intermediate → metric models |
| Engineering | SQL, dbt, Python reconciliation engine, FastAPI service (`api/`) |
| Quality | 24 pytest tests (unit/regression/edge/API) + 40 dbt tests + strict exact-cents parity |
| Config/secrets | `ops/config.py` (12-factor env), `.env.example`, no hard-coded secrets |
| Observability | structured JSON logging (`ops/logging_config.py`), audit trail (`ops/audit.py` → `audit_log.csv`) |
| Reliability | SLA & freshness gate (`scripts/sla_checks.py`) that exits non-zero on breach |
| DevOps | `Dockerfile`, `docker-compose.yml` (Postgres + API), CI + scheduled workflow |
| BI | Streamlit dashboard + Power BI star-schema export & DAX measures (`bi/powerbi/`) |
| Docs | README, architecture, data/metric dictionaries, assumptions, known limitations, release manifest |

## Two engines, one source of truth
dbt is the **governed calculation layer**; the Python engine is an **independent control**
that revalidates every metric (exact-cents parity in CI) and performs the record-level
variance decomposition that is awkward in pure SQL. Downstream consumers (API, BI) read the
governed results — Python is a checker, not a second source of truth.

## Run modes
| Mode | Command | Warehouse |
|------|---------|-----------|
| Local dev / CI | `make all` | DuckDB (`WAREHOUSE=duckdb`) |
| API | `make api` → http://localhost:8000/docs | reads governed outputs |
| Containerised | `docker compose up` | Postgres (`WAREHOUSE=postgres`) |
| Scheduled | GitHub Actions cron (`.github/workflows/scheduled.yml`) | DuckDB, then SLA gate |

## What would still be required for true production
Payment-ledger reconciliation, authN/authZ + RBAC, persisted issue/approval workflow with
audit history, monitoring/alerting/on-call, incremental processing, security review, backup &
recovery, and performance testing. Tracked in `docs/known_limitations.md`.
