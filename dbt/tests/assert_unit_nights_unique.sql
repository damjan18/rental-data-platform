select unit_id, night, count(*) as rows_per_night
from {{ ref('unit_nights') }}
group by unit_id, night
having count(*) > 1