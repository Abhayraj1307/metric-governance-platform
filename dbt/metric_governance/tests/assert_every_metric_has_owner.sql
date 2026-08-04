select r.metric_id
from {{ ref('metric_registry') }} r
left join {{ ref('metric_owner') }} o using (metric_id)
where o.metric_id is null
