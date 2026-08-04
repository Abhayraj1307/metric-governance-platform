# Metric Contract: Gross Revenue

**Plain-language definition.** The total value of orders whose payment was approved in the
month, before any refunds are taken out.

**Business question it answers.** "How much did customers commit to pay us this month?"

- **Includes:** orders with an approved payment in the month (item price + freight).
- **Excludes:** test accounts.
- **Refunds:** not applied (that is what Net Revenue is for).
- **Zero/negative values:** allowed but flagged for review.
- **Grain / owner:** calendar month · Finance Director.
- **Approved version:** `B_approval_basis` (v1.0).
