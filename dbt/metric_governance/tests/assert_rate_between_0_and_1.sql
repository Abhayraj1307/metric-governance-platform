select version, value from {{ ref('metric_on_time_delivery_rate') }}
where value is not null and (value < 0 or value > 1)
