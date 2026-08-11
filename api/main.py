"""
MetricOps analytical API (FastAPI).

Serves the governed reconciliation outputs over HTTP so downstream consumers (BI
tools, alerting, other services) read from one place instead of re-implementing
metric logic. Reads the artifacts produced by `run_reconciliation.py`.

Run:  uvicorn api.main:app --reload    (or: make api)
Docs: http://localhost:8000/docs
"""
from __future__ import annotations
import os
import sys
import time

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ops.config import settings          # noqa: E402
from ops.logging_config import get_logger  # noqa: E402

log = get_logger("api")
app = FastAPI(
    title="MetricOps — Metric Governance & Reconciliation API",
    version="0.2.0",
    description="Governed KPI values, variance decomposition, agreement trend, and "
                "reconciliation issues. Reads the outputs of the reconciliation engine.",
)


def _read(name: str) -> pd.DataFrame:
    path = os.path.join(settings.out_dir, name)
    if not os.path.exists(path):
        raise HTTPException(status_code=503, detail=(
            f"{name} not found. Run the pipeline first (`make all`)."))
    return pd.read_csv(path)


def _records(df: pd.DataFrame) -> list[dict]:
    """JSON-safe records: NaN/inf -> null (FastAPI rejects out-of-range floats)."""
    import numpy as np
    clean = df.replace([np.inf, -np.inf], np.nan)
    return clean.astype(object).where(pd.notnull(clean), None).to_dict("records")


@app.middleware("http")
async def _timing(request, call_next):
    t0 = time.time()
    response = await call_next(request)
    dur = int((time.time() - t0) * 1000)
    log.info("request", extra={"stage": request.url.path, "duration_ms": dur})
    response.headers["X-Response-Time-ms"] = str(dur)
    return response


@app.get("/health", tags=["ops"])
def health():
    """Liveness + readiness: reports whether governed outputs are present."""
    ready = os.path.exists(os.path.join(settings.out_dir, "metric_versions.csv"))
    return {"status": "ok", "ready": ready, "warehouse": settings.warehouse}


@app.get("/metrics", tags=["metrics"])
def list_metrics():
    df = _read("metric_versions.csv")
    reg = pd.read_csv(os.path.join(settings.seeds_dir, "metric_registry.csv"))
    approved = dict(zip(reg.metric_name, reg.current_approved_version))
    out = []
    for m in sorted(df.metric.unique()):
        sub = df[df.metric == m]
        out.append({"metric": m, "approved_version": approved.get(m),
                    "versions": int(sub.version.nunique())})
    return {"metrics": out}


@app.get("/metrics/{metric}/versions", tags=["metrics"])
def metric_versions(metric: str):
    df = _read("metric_versions.csv")
    sub = df[df.metric == metric]
    if sub.empty:
        raise HTTPException(404, f"Unknown metric '{metric}'")
    return {"metric": metric, "versions": _records(sub[["version","value"]])}


@app.get("/variance/net_revenue", tags=["reconciliation"])
def net_revenue_variance():
    return _read("net_revenue_variance.csv").iloc[0].to_dict()


@app.get("/decomposition/net_revenue", tags=["reconciliation"])
def net_revenue_decomposition():
    df = _read("net_revenue_decomposition.csv")
    return {"causes": _records(df)}


@app.get("/agreement", tags=["reconciliation"])
def agreement(status: str | None = Query(None, description="filter: AGREE / DISAGREE")):
    df = _read("agreement_timeseries.csv")
    if status:
        df = df[df.agreement_status == status.upper()]
    return {"periods": _records(df)}


@app.get("/issues", tags=["governance"])
def issues(metric: str | None = None, severity: str | None = None):
    df = _read("reconciliation_issues.csv")
    if metric:
        df = df[df.metric == metric]
    if severity:
        df = df[df.severity == severity]
    return {"count": int(len(df)), "issues": _records(df)}


@app.exception_handler(HTTPException)
async def _http_exc(request, exc):
    log.warning("http_error", extra={"stage": request.url.path})
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
