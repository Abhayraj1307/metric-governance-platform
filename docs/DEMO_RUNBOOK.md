# Demo Runbook — Running & Presenting the Platform

A step-by-step guide to run the project on your computer and deliver a confident ~8-minute
live demo to a client. No API key or internet service is required — everything runs locally.

---

## A. One-time setup (about 5 minutes)

**Prerequisites:** Python 3.10+ and `git`. Check with `python3 --version`.

```bash
# 1. Open the project folder in a terminal
cd metric-governance-platform

# 2. (Recommended) create an isolated environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install everything (data tools + dbt + Streamlit + pytest)
make setup
```

If `make` is unavailable (some Windows setups), run the equivalent directly:
`pip install -r requirements-dev.txt`.

---

## B. Build everything and verify it (about 1 minute)

```bash
make all
```

This runs the whole chain and prints its own proof at each step:

1. `pytest` — 15 tests pass (exact expected values for all five KPIs).
2. Data generation — synthetic Apr–Jun 2026 dataset.
3. Reconciliation — ends with `RECONCILIATION CHECK: PASSED (100% explained)`.
4. `dbt build` — builds all models and runs governance tests.
5. Parity — ends with `PARITY CHECK: PASSED (Python == dbt … 15/15)`.

> **Talking point for the client:** "Before I show you a single chart, the system has just
> proved to itself that the numbers are internally consistent — tests, a governed model build,
> and a check that our two independent engines agree to the cent."

---

## C. Launch the dashboard

```bash
make dashboard
```

Your browser opens `http://localhost:8501`. Leave the terminal running; press `Ctrl+C` to stop.

---

## D. The 8-minute demo script (what to click, what to say)

**0. Frame the problem (30s).**
> "Your teams reported three different net-revenue numbers for June. None was wrong — each used a
> different unwritten definition. This platform makes those definitions explicit and reconciles them."

**1. Page 1 — Executive confidence (90s).**
Point to the KPI cards and the "±% across definitions" figure.
> "Each card shows the approved value and how much the alternatives disagree. Net revenue swings
> about 13% depending on definition — that's the meeting argument, quantified."
Then the open-issues panel:
> "These issues are generated automatically from materiality thresholds — nothing is typed in by hand."

**2. Page 2 — Definition comparison (90s).**
Select `net_revenue`, then `completed_orders`.
> "Here are the three competing definitions side by side, and their trend over time. Finance sits
> below the Executive dashboard every month — a systematic gap, not a one-off."

**3. Page 3 — Variance decomposition (2 min) — the centrepiece.**
> "This is the heart of it. The $3.36M gap is broken into four named business rules that sum to
> exactly the total. The biggest is refund timing, then unpaid orders, then test accounts, then
> date basis. Note there is no 'canceled orders' cause — both definitions exclude them, which
> matches our approved contract."
Read the plain-English sentence the page generates.

**4. Page 4 — Record investigation (90s).**
Filter by `refund_timing_treatment`.
> "Every dollar traces to specific orders. If Finance challenges the number, we show them the exact
> transactions — this is the audit trail."

**5. Page 5 — Governance (60s).**
> "Finally, the governance layer: every KPI has an owner, an approver, a version, materiality
> thresholds, and a change log. This is what turns a report into a governed metric."

**6. Close (30s).**
> "So: definitions made explicit, disagreement quantified to the dollar, traced to individual
> orders, one approved definition recommended and defended — and the whole pipeline reruns on new
> data with a single command."

---

## E. Optional deeper proof (for a technical audience)

- Change the reporting period without touching code:
  `make reconcile PERIOD_START=2026-05-01 PERIOD_END=2026-06-01`
- Show the parity guarantee explicitly:
  `make dbt && make parity`
- Open `tests/test_reconciliation.py` and show the hand-calculated expected values.

---

## F. If something goes wrong (graceful fallbacks)

- **Dashboard shows a warning about missing files:** run `make all` first, then `make dashboard`.
- **DuckDB file-lock error on a synced folder (OneDrive/Dropbox):** the tools already write the
  database to a temp location; if needed, set `export GOV_DUCKDB=/tmp/gov.duckdb` and rerun.
- **`dbt` not found:** ensure your virtual environment is active (`source .venv/bin/activate`).
- **No time to run live:** walk through `docs/CLIENT_REPORT.md` and `docs/reconciliation_report.md`
  — they contain the same figures the dashboard shows.

---

## G. Two-minute version (if the client is short on time)

1. `make all` — narrate the five green checks.
2. `make dashboard` → Page 3 (variance decomposition) → Page 4 (record drill-down).
3. Close with the recommendation from `docs/CLIENT_REPORT.md` §5.
