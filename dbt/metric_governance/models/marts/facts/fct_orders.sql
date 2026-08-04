{{ config(materialized='table') }}
-- One row per order after de-duplication; carries eligibility flags used by
-- every metric version (is_test_account, has_payment) so definitions stay consistent.
with dedup as (
  select *, row_number() over (partition by order_id order by order_created_at) as rn
  from {{ ref('stg_orders') }}
), g as (
  select order_id, sum(price + freight_value) as gross_value
  from {{ ref('stg_order_items') }} group by order_id
), c as (
  select customer_id, customer_unique_id, coalesce(is_test_account, 0) as is_test_account
  from {{ ref('stg_customers') }}
)
select o.order_id, o.customer_id, o.order_status,
       try_cast(o.order_created_at as timestamp)      as created_at,
       try_cast(o.payment_approved_at as timestamp)   as approved_at,
       try_cast(o.delivered_at as timestamp)          as delivered_at,
       try_cast(o.estimated_delivery_at as timestamp) as est_delivery_at,
       cast(coalesce(g.gross_value, 0) as decimal(18,2)) as gross_value,
       c.customer_unique_id,
       coalesce(c.is_test_account, 0)                 as is_test_account,
       (try_cast(o.payment_approved_at as timestamp) is not null) as has_payment
from dedup o
left join g using (order_id)
left join c using (customer_id)
where o.rn = 1
