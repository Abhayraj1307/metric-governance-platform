# Metric Contract: Net Revenue

**Plain-language definition.** Net Revenue is the money we actually earned in a month
after giving refunds back. We count a sale in the month its payment was approved, and
we subtract a refund in the month the refund happened (not the month of the original sale).

**Business question it answers.** "How much revenue did we truly keep this month?"

- **Includes:** orders whose payment was approved during the month.
- **Excludes:** test accounts, failed payments, and canceled orders.
- **When it is calculated:** monthly, frozen at month-end, with a controlled restatement at T+5 for late refunds.
- **Refunds:** deducted in the month the refund was created.
- **Cancellations:** excluded entirely.
- **Grain / owner / approver:** calendar month · Finance Director · CFO.
- **Approved version:** `A_finance_canonical` (v2.1, effective 2026-07-01).

The implementation matches this contract exactly (verified by `tests/test_reconciliation.py`
and the dbt population-guard tests): the canonical population contains no canceled orders and
no test accounts.

**Why not the alternatives?** The Exec dashboard counted orders by *creation* date and never
subtracted refunds, which inflates the figure. The analyst's *delivered-only* view answers a
fulfilment question, not a revenue-earned question. See `docs/reconciliation_report.md`.
