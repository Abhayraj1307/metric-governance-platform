{{ config(materialized='table') }}
select order_id, payment_sequential, payment_type, payment_value,
       cast(payment_approved_at as timestamp) as approved_at
from {{ ref('stg_payments') }}
