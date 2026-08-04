-- The canonical Net Revenue population must contain zero test accounts.
select order_id from {{ ref('int_net_revenue_population') }} where is_test_account = 1
