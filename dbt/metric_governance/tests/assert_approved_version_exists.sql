-- Registry's current_approved_version must exist in metric_version for that metric.
select r.metric_id, r.current_approved_version
from {{ ref('metric_registry') }} r
left join {{ ref('metric_version') }} v
  on v.metric_id = r.metric_id and v.version = r.current_approved_version
where v.version is null
