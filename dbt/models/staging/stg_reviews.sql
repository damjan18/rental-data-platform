-- Booking.com scores 1-10, Airbnb 1-5 stars; everything is converted to a 1-10 scale
with source as (

    select
        *,
        case when channel = 'airbnb' then 2.0 else 1.0 end as scale_factor
    from {{ source('bronze', 'reviews') }}

)

select
    review_id,
    reservation_id,
    channel,
    cast(submitted_on as date) as submitted_on,
    round(cast(overall as double) * scale_factor, 1) as overall_score,
    round(cast(cleanliness as double) * scale_factor, 1) as cleanliness_score,
    round(cast(location as double) * scale_factor, 1) as location_score,
    round(cast(value as double) * scale_factor, 1) as value_score,
    cast(overall as double) as overall_score_raw
from source