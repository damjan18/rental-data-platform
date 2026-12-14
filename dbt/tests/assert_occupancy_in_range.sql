select unit_id, month, occupancy
from {{ ref('kpi_monthly_unit') }}
where occupancy < 0 or occupancy > 1