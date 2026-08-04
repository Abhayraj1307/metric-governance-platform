{{ config(materialized='table') }}
-- Three genuinely distinct cohorts (delivery-period, promise, creation).
with o as (select * from {{ ref('fct_orders') }})
select 'A_delivery_period_cohort' as version,
       avg(case when {{ in_month('delivered_at') }}
                then case when delivered_at <= est_delivery_at then 1.0 else 0 end end) as value from o
union all select 'B_promise_cohort',
       avg(case when {{ in_month('est_delivery_at') }}
                then case when delivered_at is not null and delivered_at <= est_delivery_at then 1.0 else 0 end end) from o
union all select 'C_creation_cohort',
       avg(case when {{ in_month('created_at') }} and delivered_at is not null
                then case when delivered_at <= est_delivery_at then 1.0 else 0 end end) from o
