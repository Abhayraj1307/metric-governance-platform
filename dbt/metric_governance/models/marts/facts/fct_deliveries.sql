{{ config(materialized='table') }}
select order_id,
       cast(delivered_at as timestamp) as delivered_at,
       cast(estimated_delivery_at as timestamp) as est_delivery_at,
       is_on_time
from {{ ref('stg_deliveries') }}
