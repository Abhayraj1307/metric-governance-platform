"""Smoke tests for the MetricOps FastAPI service (uses fastapi TestClient)."""
from __future__ import annotations
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402
from api.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_metrics_shape():
    r = client.get("/metrics")
    # 200 when outputs exist, 503 when the pipeline hasn't been run — both are valid contracts
    assert r.status_code in (200, 503)
    if r.status_code == 200:
        metrics = r.json()["metrics"]
        assert any(m["metric"] == "net_revenue" for m in metrics)


def test_unknown_metric_404():
    r = client.get("/metrics/not_a_metric/versions")
    assert r.status_code in (404, 503)


def test_issues_filterable():
    r = client.get("/issues", params={"metric": "net_revenue"})
    assert r.status_code in (200, 503)
