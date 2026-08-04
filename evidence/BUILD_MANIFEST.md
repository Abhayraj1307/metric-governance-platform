# Build Manifest — execution evidence

This manifest records the environment and the results of the latest full run. Every
figure in the client report traces to the artifacts in this `evidence/` folder.

| Field | Value |
|-------|-------|
| Build / commit | 36ddacf |
| Execution date (UTC) | 2026-07-28T00:28:16Z |
| Scenario | stress (large definitional gap) |
| Reporting window | 2026-04-01 .. 2026-07-01 (anchor month June) |
| Python | 3.10.12 |
| DuckDB | 1.5.5 |
| dbt |   - installed: 1.7.14 |
| Seed / order volume | 42 / 60,000 requested |
| Rows: orders / items / refunds / customers | 60120 / 149733 / 5023 / 15300 |

## Results (this run)
| Stage | Result | Evidence file |
|-------|--------|---------------|
| Unit + regression tests | 20 passed | test_report.txt |
| Reconciliation | 100% of variance attributed (residual < $0.01) | reconciliation_run.txt |
| dbt build | 69 nodes PASS, 0 ERROR (25 models, 4 seeds, 40 tests) | dbt_build.txt |
| Python ↔ dbt parity | 15 / 15, EXACT quantised-cents equality (no tolerance) | parity_report.txt |
| Materiality discrimination | flags 2.4% gap, ignores 1.4% gap | materiality_demonstration.md |
| Second scenario (governed) | smaller gap month, still material | scenario_governed_run.txt |

## Reproduce
```
make all        # tests -> data -> reconcile -> dbt build -> parity
make dashboard  # launch the 5-page dashboard
```
