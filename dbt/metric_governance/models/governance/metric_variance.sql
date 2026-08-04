{{ config(materialized='table') }}
-- Signed / absolute / percentage variance between the two headline Net Revenue versions.
with a as (select value from {{ ref('metric_net_revenue') }} where version = 'A_finance_canonical'),
     b as (select value from {{ ref('metric_net_revenue') }} where version = 'B_exec_created_no_refund_deduct')
select 'net_revenue' as metric,
       '{{ var("period_start") }}' as period_start,
       a.value as value_a, b.value as value_b,
       a.value - b.value as signed_variance,
       abs(a.value - b.value) as absolute_variance,
       round(100 * (a.value - b.value) / nullif(b.value, 0), 3) as percentage_variance
from a, b
