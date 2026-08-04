-- Fails if any metric has other than exactly one approved version.
select metric_id, count(*) as approved_count
from {{ ref('metric_version') }}
where lower(cast(is_approved as varchar)) = 'true'
group by metric_id
having count(*) <> 1
