{{ config(materialized='table') }}
-- SIMULATED source. refund_created_at drives refund-month treatment.
select order_id, refund_amount, is_full_refund,
       cast(refund_created_at as timestamp) as refund_at, source
from {{ ref('stg_refunds') }}
