# Metric Reconciliation & KPI Governance Platform
SEED   ?= 42
ORDERS ?= 60000
PERIOD_START ?= 2026-06-01
PERIOD_END   ?= 2026-07-01
export GOV_DUCKDB ?= /tmp/governance.duckdb
DBT_DUCKDB ?= /tmp/dbt_gov.duckdb

.PHONY: setup data test reconcile dbt parity dashboard all clean

setup:
	pip install -r requirements-dev.txt

data:
	python scripts/generate_synthetic_data.py --seed $(SEED) --orders $(ORDERS)

test:
	python -m pytest tests/ -q

reconcile:
	python scripts/run_reconciliation.py --period-start $(PERIOD_START) --period-end $(PERIOD_END)

dbt:
	cd dbt/metric_governance && GOV_DUCKDB=$(DBT_DUCKDB) SYNTH_DIR=$(CURDIR)/data/synthetic \
	  dbt build --profiles-dir . --vars '{"period_start":"$(PERIOD_START)","period_end":"$(PERIOD_END)"}'

parity:
	GOV_DUCKDB=$(DBT_DUCKDB) python scripts/check_parity.py

dashboard:
	streamlit run bi/streamlit_app.py

all: data test reconcile dbt parity
	@echo "Pipeline complete: tests + reconciliation + dbt build + parity all passed."
	@echo "Launch the dashboard with:  make dashboard"

clean:
	rm -f data/synthetic/*.csv data/out/*.csv $(GOV_DUCKDB)* $(DBT_DUCKDB)*

coverage:
	python -m pytest tests/ --cov=scripts --cov-report=term-missing

api:
	uvicorn api.main:app --host $$API_HOST --port $$API_PORT --reload

sla:
	python scripts/sla_checks.py

export:
	python scripts/export_star_schema.py
