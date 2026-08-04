# Assumptions & Limitations

This is a portfolio-scale demonstration. To avoid overstating financial accuracy,
the following assumptions are explicit. None implements a real accounting standard.

1. **Currency** is treated as a single currency (USD) for demonstration; no FX conversion
   is performed even though a `timezone_rule`/FX field is documented in the registry.
2. **Refunds are simulated.** The `refunds` table has no real Olist equivalent; every row is
   labelled `source = 'SIMULATED'`. Refund dates and amounts are synthetic.
3. **`is_test_account` is simulated** — flagged synthetically, not sourced from a real system.
4. **Gross order value = item price + freight.** Taxes, discounts, coupons, gift cards, and
   marketplace fees are out of scope.
5. **Payment approval approximates revenue recognition.** This is a modelling choice, not a
   GAAP/IFRS revenue-recognition treatment.
6. **Returns are modelled as full refunds.** There is no separate physical-returns feed.
7. **Time zone** is treated as a single store-local zone (America/Sao_Paulo). Near-midnight
   boundary effects are represented in data but not reconciled across multiple zones.
8. **Late-arriving data** is represented (July-dated payments/refunds within each window) but
   the T+5 restatement workflow is documented, not fully automated with snapshots.
9. **Numbers are reproducible from the implementation** (`make all`), not asserted from an
   external source. No business savings or ROI figures are invented.
10. **Money precision.** Monetary values use 2-decimal (cent) precision — `DECIMAL(18,2)` in dbt
    and rounding in Python. Float intermediate sums are acceptable at this data scale.
11. **Refund attribution.** Refunds are attributed at the individual refund-record grain (never
    pre-aggregated to the order with a single MIN date), so a later-month refund is deducted in
    its own month. The generator currently emits at most one refund per order, but the engine
    handles multiple refunds across months (tested).
12. **Time zone is documentation, not enforced.** The registry states `America/Sao_Paulo`, but
    timestamps are treated as naive local time; no explicit conversion is performed in code.
13. **"100% explained" means attribution, not causality.** We attribute 100% of the *calculated*
    difference between two documented definitions to record-level rule differences. We did not
    investigate or validate a real-world production discrepancy.
