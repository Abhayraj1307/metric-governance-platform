# Data Dictionary

> **Simulated fields are flagged.** The real Olist dataset has no refund detail and no
> test-account flag; those are synthesised here and labelled so they are never mistaken for
> source truth.

## Source / staging tables
### orders
| Column | Type | Notes |
|--------|------|-------|
| order_id | text | Not unique in raw (duplicate-record edge case); deduped in `fct_orders`. |
| customer_id | text | FK to customers; may duplicate a unique customer. |
| order_status | text | delivered/shipped/canceled/invoiced/processing/unavailable. |
| order_created_at | timestamp | Order creation (store-local). |
| payment_approved_at | timestamp | Blank when payment failed/missing. |
| estimated_delivery_at | timestamp | Promised delivery date. |
| delivered_at | timestamp | Blank when not delivered or timestamp missing. |

### order_items
order_id, order_item_id, product_id, seller_id, price, freight_value. Price may be 0 or
negative (edge case), flagged downstream.

### payments
order_id, payment_sequential (multiple rows per order = installments/methods), payment_type,
payment_value, payment_approved_at.

### refunds  — **SIMULATED**
| Column | Type | Notes |
|--------|------|-------|
| order_id | text | FK. |
| refund_amount | numeric | Partial or full. |
| is_full_refund | 0/1 | |
| refund_created_at | timestamp | Often lands in the month *after* the sale (drives refund-timing variance). |
| source | text | Always `SIMULATED`. |

### deliveries
order_id, delivered_at, estimated_delivery_at, is_on_time.

### customers
customer_id, customer_unique_id (resolves duplicates), customer_state,
**is_test_account** (0/1, **SIMULATED**).

### products / sellers
product_id, category (nullable → `UNCATEGORIZED`), base_price · seller_id, seller_state.

## Analytics model (dbt marts)
- **Facts:** fct_orders, fct_order_items, fct_payments, fct_refunds, fct_deliveries.
- **Dims:** dim_customer, dim_product, dim_seller, dim_date, dim_order_status.
- **Metrics:** metric_net_revenue, metric_completed_orders (3 versions each; others in the Python engine).
- **Governance:** metric_registry, metric_version, metric_owner, metric_change_log,
  metric_reconciliation_result, metric_variance.

## Edge cases represented
Multiple payments per order · partial/full refunds · canceled-but-paid · delivered-then-returned
(returns modelled via full refunds) · missing delivery timestamps · duplicate order records ·
duplicate customer identifiers · month-boundary orders · zero/negative order values ·
test accounts · failed payments · late-arriving (July) payments & refunds · null product categories.
