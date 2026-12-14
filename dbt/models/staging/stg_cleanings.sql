select
    cleaning_id,
    unit_id,
    reservation_id,
    cast(cleaning_date as date) as cleaning_date,
    cleaning_type,
    cleaner_id,
    cast(duration_min as integer) as duration_min,
    cast(cost as decimal(10, 2)) as cost,
    cast(guest_charge as decimal(10, 2)) as guest_charge
from {{ source('bronze', 'cleanings') }}