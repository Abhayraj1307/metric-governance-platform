{{ config(materialized='table') }}
-- The exact set of orders summed by the CANONICAL Net Revenue (A_finance_canonical).
-- Materialising it lets a test prove the eligibility filters are actually applied.
select o.order_id, o.customer_unique_id, o.gross_value, o.is_test_account, o.order_status
from {{ ref('fct_orders') }} o
where {{ in_month('o.approved_at') }}
  and o.order_status <> 'canceled'
  and o.is_test_account = 0
  and o.has_payment
