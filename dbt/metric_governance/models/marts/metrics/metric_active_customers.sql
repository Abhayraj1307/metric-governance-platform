{{ config(materialized='table') }}
with o as (select * from {{ ref('fct_orders') }})
select 'A_any_order_created' as version,
       count(distinct case when {{ in_month('created_at') }} and is_test_account = 0 then customer_unique_id end) as value from o
union all select 'B_paid_order_only',
       count(distinct case when {{ in_month('approved_at') }} and is_test_account = 0 and has_payment then customer_unique_id end) from o
union all select 'C_delivered_only',
       count(distinct case when {{ in_month('delivered_at') }} and is_test_account = 0 then customer_unique_id end) from o
