{{ config(materialized='table') }}
-- THREE competing Net Revenue definitions. A is canonical (matches contract):
-- approval basis, EXCLUDE canceled + test + failed payments, refunds deducted in
-- the month EACH refund record occurs (refund-record grain, not MIN-per-order).
with o as (select * from {{ ref('fct_orders') }}),
rf as (select * from {{ ref('fct_refunds') }})
select 'A_finance_canonical' as version,
       cast(
         sum(case when {{ in_month('o.approved_at') }} and o.order_status <> 'canceled'
                  and o.is_test_account = 0 and o.has_payment then o.gross_value end)
       - coalesce((select sum(rf.refund_amount) from rf join o o2 using (order_id)
                   where {{ in_month('rf.refund_at') }} and o2.order_status <> 'canceled'
                     and o2.is_test_account = 0), 0)
       as decimal(18,2)) as value
from o
union all
select 'B_exec_created_no_refund_deduct',
       cast(sum(case when {{ in_month('o.created_at') }} and o.order_status <> 'canceled'
                     then o.gross_value end) as decimal(18,2))
from o
union all
select 'C_analyst_delivered_only',
       cast(
         sum(case when {{ in_month('o.delivered_at') }} and o.order_status <> 'canceled'
                  and o.is_test_account = 0 then o.gross_value end)
       - coalesce((select sum(rf.refund_amount) from rf join o o2 using (order_id)
                   where rf.is_full_refund = 1 and {{ in_month('o2.delivered_at') }}
                     and o2.order_status <> 'canceled' and o2.is_test_account = 0), 0)
       as decimal(18,2))
from o
