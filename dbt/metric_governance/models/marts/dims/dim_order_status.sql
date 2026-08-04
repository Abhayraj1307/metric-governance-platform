{{ config(materialized='table') }}
select status, is_revenue_eligible from (values
  ('delivered',  true),
  ('shipped',    true),
  ('invoiced',   true),
  ('processing', true),
  ('canceled',   false),
  ('unavailable',false)
) as t(status, is_revenue_eligible)
