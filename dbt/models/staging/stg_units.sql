select
    unit_id,
    owner_id,
    neighborhood,
    unit_type,
    cast(bedrooms as integer) as bedrooms,
    cast(max_guests as integer) as max_guests,
    cast(beach_distance_m as integer) as beach_distance_m,
    sea_view = 'True' as has_sea_view,
    has_parking = 'True' as has_parking,
    cast(price_low as integer) as price_low,
    cast(price_high as integer) as price_high,
    cast(listed_since as date) as listed_since
from {{ source('bronze', 'units') }}