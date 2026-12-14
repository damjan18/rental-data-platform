select
    owner_id,
    cast(unit_count as integer) as unit_count,
    package as current_package,
    cast(joined_at as date) as joined_at,
    neighborhood
from {{ source('bronze', 'owners') }}