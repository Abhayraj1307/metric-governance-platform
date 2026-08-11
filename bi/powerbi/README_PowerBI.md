# Power BI Executive Dashboard — setup

The Streamlit app is the interactive/dev surface; this is the **executive BI layer**.
No `.pbix` binary is committed (build it locally from these building blocks).

## 1. Generate the model
```
make all                      # produces data/out/*
python scripts/export_star_schema.py
```
This writes a conformed star schema to `bi/powerbi/star_schema/`.

## 2. Load into Power BI Desktop
1. **Get Data → Text/CSV** → import every file in `star_schema/`.
2. In **Model view**, create relationships:
   - `dim_metric[metric]` → `fact_metric_values[metric]` (1:*)
   - `dim_metric[metric]` → `fact_issues[metric]` (1:*)
   - `dim_period[period]` → `fact_metric_values[period]` (1:*)
   - `dim_version` on (`metric`,`version`) → `fact_metric_values`
3. **Modeling → New measure** → paste each measure from `measures.dax`.

## 3. Suggested pages (mirrors the 5 dashboard pages)
- **Executive confidence** — cards: `Approved Value`, `Definition Spread %`, `Material Open Issues`.
- **Definition comparison** — bar of `Metric Value` by `version`; line of Finance vs Exec over `dim_period`.
- **Variance decomposition** — `fact_issues` / decomposition table with drill-through.
- **Governance** — table from `dim_metric` (owner, approver, approved version) + `Open Issues`.

## 4. Refresh
Point Power BI at the same `star_schema/` folder (or a Postgres `analytics` schema when
`WAREHOUSE=postgres`) and schedule refresh after the daily pipeline.
