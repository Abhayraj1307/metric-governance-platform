{{ config(materialized='table') }}
select product_id, coalesce(category, 'UNCATEGORIZED') as category, base_price
from {{ ref('stg_products') }}
