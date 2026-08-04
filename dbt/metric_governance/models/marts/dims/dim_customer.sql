{{ config(materialized='table') }}
-- Resolves duplicate customer_id -> one customer_unique_id (identity edge case)
select customer_unique_id,
       any_value(customer_state) as customer_state,
       max(is_test_account)      as is_test_account,   -- SIMULATED flag
       count(*)                  as source_row_count
from {{ ref('stg_customers') }}
group by customer_unique_id
