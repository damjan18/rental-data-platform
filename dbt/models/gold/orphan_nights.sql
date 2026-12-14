with nights as (

    select
        unit_id,
        neighborhood,
        night,
        night_status,
        -- consecutive nights with the same status get the same island_id
        row_number() over (partition by unit_id order by night)
            - row_number() over (partition by unit_id, night_status order by night) as island_id
    from {{ ref('unit_nights') }}
    where is_past

),

islands as (

    select
        unit_id,
        neighborhood,
        night_status,
        island_id,
        min(night) as start_night,
        max(night) as end_night,
        count(*) as length
    from nights
    group by 1, 2, 3, 4

),

ordered as (

    select
        *,
        lag(night_status) over (partition by unit_id order by start_night) as previous_status,
        lead(night_status) over (partition by unit_id order by start_night) as next_status
    from islands

)

select
    unit_id,
    neighborhood,
    date_trunc('month', start_night) as month,
    start_night,
    end_night,
    length as orphan_nights
from ordered
where night_status = 'available'
    and length <= 2
    and previous_status = 'booked'
    and next_status = 'booked'