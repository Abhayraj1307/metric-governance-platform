{{ config(materialized='table') }}
with o as (select * from {{ ref('fct_orders') }})
select 'A_created_basis' as version,
       cast(sum(case when {{ in_month('created_at') }} and is_test_account = 0 then gross_value end) as decimal(18,2)) as value from o
union all select 'B_approval_basis',
       cast(sum(case when {{ in_month('approved_at') }} and is_test_account = 0 and has_payment then gross_value end) as decimal(18,2)) from o
union all select 'C_delivered_basis',
       cast(sum(case when {{ in_month('delivered_at') }} and is_test_account = 0 then gross_value end) as decimal(18,2)) from o
