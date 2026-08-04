select 'completed_orders' m, value from {{ ref('metric_completed_orders') }} where value < 0
union all select 'active_customers', value from {{ ref('metric_active_customers') }} where value < 0
