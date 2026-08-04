select metric_id, version, count(*) n
from {{ ref('metric_version') }}
group by metric_id, version having count(*) > 1
