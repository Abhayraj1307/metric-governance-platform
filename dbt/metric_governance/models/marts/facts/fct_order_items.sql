{{ config(materialized='table') }}
select order_id, order_item_id, product_id, seller_id, price, freight_value,
       (price + freight_value) as item_gross
from {{ ref('stg_order_items') }}
