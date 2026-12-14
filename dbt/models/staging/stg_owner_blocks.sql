select
    unit_id,
    cast(start_date as date) as start_date,
    cast(end_date as date) as end_date
from {{ source('bronze', 'owner_blocks') }}