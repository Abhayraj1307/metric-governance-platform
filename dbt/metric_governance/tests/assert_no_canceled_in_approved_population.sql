-- The canonical Net Revenue population must contain zero canceled orders.
select order_id from {{ ref('int_net_revenue_population') }} where order_status = 'canceled'
