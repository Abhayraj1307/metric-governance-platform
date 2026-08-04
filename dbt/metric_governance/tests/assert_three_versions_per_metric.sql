-- Fails if any metric does not have exactly three competing versions.
select metric_id, count(*) as version_count
from {{ ref('metric_version') }}
group by metric_id
having count(*) <> 3
