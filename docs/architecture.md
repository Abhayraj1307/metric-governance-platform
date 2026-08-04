# Architecture

```mermaid
flowchart TD
    subgraph SRC[Source data]
      A1[Synthetic generator<br/>or Olist CSVs]
    end
    subgraph LOAD[Ingest]
      A1 --> B1[DuckDB raw tables]
    end
    subgraph DBT[dbt transforms]
      B1 --> C1[staging<br/>stg_*]
      C1 --> C2[facts<br/>fct_orders/items/payments/refunds/deliveries]
      C1 --> C3[dims<br/>dim_customer/product/seller/date/order_status]
      C2 --> D1[metric models<br/>3 versions x metric]
      C3 --> D1
      D1 --> D2[governance models<br/>variance / decomposition]
    end
    subgraph GOV[Governance layer]
      E1[(metric_registry)]
      E2[(metric_version)]
      E3[(metric_owner)]
      E4[(metric_change_log)]
      E5[(metric_reconciliation_result)]
    end
    subgraph PY[Reconciliation engine]
      F1[run_reconciliation.py<br/>exact per-record decomposition]
    end
    subgraph BI[Streamlit dashboard]
      G1[1 Exec confidence]
      G2[2 Definition comparison]
      G3[3 Variance decomposition]
      G4[4 Record investigation]
      G5[5 Metric governance]
    end
    D2 --> E5
    C2 --> F1
    F1 --> E5
    E1 & E2 & E3 & E4 & E5 --> BI
    D1 --> BI
```

## Layers
1. **Ingest** — synthetic generator (or real Olist CSVs) → DuckDB raw tables.
2. **dbt transforms** — staging cleans/types; facts & dims form the analytics-ready model;
   metric models materialise the three competing versions; governance models compute variance.
3. **Governance layer** — registry, versions, owners, change log, and reconciliation results
   are the durable record of "what is approved and why".
4. **Reconciliation engine** — Python does the exact per-record variance decomposition that
   proves 100% of the gap is attributable to named causes.
5. **Dashboard** — five pages from executive confidence down to record-level drilldown.

## Key design choices
- **DuckDB** for zero-setup, file-based analytics that runs anywhere (incl. CI).
- **Decomposition = grouping exact deltas**, so reconciliation cannot silently drift.
- **Governance as data** (seeds/tables), so definition changes are versioned and auditable.

## Two engines, one truth
The Python engine and the dbt models both compute the 15 metric versions. Rather than let
them drift, `scripts/check_parity.py` asserts they are equal to the cent (15/15) and runs in
CI. Python is authoritative for the record-level variance decomposition (which is awkward in
pure SQL); dbt is authoritative for the metric values and carries the governance tests
(`assert_no_test_accounts_in_approved_population`, `assert_one_approved_version_per_metric`,
relationships from the change log/version seeds back to the registry, etc.). An
`int_net_revenue_population` model materialises the canonical population so a test can prove
the eligibility filters are actually applied. The `reconciliation_issue` table is generated
from materiality thresholds in the registry and feeds the dashboard's open-issue list.
