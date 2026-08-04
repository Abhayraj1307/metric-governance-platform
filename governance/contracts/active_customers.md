# Metric Contract: Active Customers

**Plain-language definition.** The number of distinct customers who paid for at least one
order during the month. Customers with multiple logins/IDs are counted once.

**Business question it answers.** "How many real customers were active this month?"

- **Includes:** distinct `customer_unique_id` with an approved payment in the month.
- **Excludes:** test accounts; unpaid/created-only orders.
- **Identity:** duplicate customer records are resolved to one unique customer.
- **Grain / owner:** calendar month · Product Manager.
- **Approved version:** `B_paid_order_only` (v1.0).
