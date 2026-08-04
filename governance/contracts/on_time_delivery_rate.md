# Metric Contract: On-Time Delivery Rate

**Plain-language definition.** Of the orders delivered this month, the share that arrived on
or before their estimated delivery date.

**Business question it answers.** "Are we hitting our delivery promises?"

- **Includes:** orders delivered in the month with a real delivery timestamp.
- **Excludes:** orders with a missing delivery timestamp (cannot be judged).
- **Calculation:** delivered_at <= estimated_delivery_at, averaged over eligible deliveries.
- **Grain / owner:** calendar month · Head of Operations.
- **Approved version:** `A_delivery_period_cohort` (v1.1).

**Three genuinely distinct versions** (they answer different operational questions):

- `A_delivery_period_cohort` (canonical) — among orders *delivered* in the month, share on time.
- `B_promise_cohort` — among orders whose *promised* (estimated) delivery date falls in the
  month, share delivered on or before the promise. Reads lower because some promised orders
  slipped or have not yet arrived.
- `C_creation_cohort` — among orders *created* in the month that were eventually delivered,
  share on time.

These are computed independently and differ materially (58.2% / 38.7% / 57.4% in the
reference run), which is exactly why naming the cohort matters.
