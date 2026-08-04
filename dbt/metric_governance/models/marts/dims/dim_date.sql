{{ config(materialized='table') }}
with days as (
  select cast(range as date) as date_day
  from range(date '2026-01-01', date '2026-12-31', interval 1 day)
)
select date_day,
       extract(year from date_day) as year,
       extract(month from date_day) as month,
       date_trunc('month', date_day) as month_start,
       strftime(date_day, '%Y-%m') as year_month
from days
