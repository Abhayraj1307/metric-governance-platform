{{ config(materialized='table') }}
with o as (select * from {{ ref('fct_orders') }})
select 'A_ops_delivered' as version,
       count(distinct case when {{ in_month('delivered_at') }} and order_status = 'delivered' then order_id end) as value from o
union all select 'B_product_created_not_canceled',
       count(distinct case when {{ in_month('created_at') }} and order_status <> 'canceled' then order_id end) from o
union all select 'C_paid_not_canceled',
       count(distinct case when {{ in_month('approved_at') }} and order_status <> 'canceled' then order_id end) from o
