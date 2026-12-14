with turnover_stays as (

    select distinct reservation_id
    from {{ ref('stg_cleanings') }}
    where cleaning_type = 'turnover'

),

extras as (

    select
        reservation_id,
        count(*) as extra_cleanings,
        sum(cast(guest_charge as double)) as extra_revenue
    from {{ ref('stg_cleanings') }}
    where cleaning_type = 'extra'
    group by 1

),

stays as (

    select
        r.reservation_id,
        r.guest_country,
        case
            when r.nights <= 3 then '1-3'
            when r.nights <= 6 then '4-6'
            when r.nights <= 9 then '7-9'
            else '10+'
        end as stay_length,
        coalesce(e.extra_cleanings, 0) > 0 as has_extra_cleaning,
        coalesce(e.extra_revenue, 0) as extra_revenue
    from {{ ref('reservations') }} r
    join turnover_stays t on t.reservation_id = r.reservation_id
    left join extras e on e.reservation_id = r.reservation_id

)

select
    stay_length,
    count(*) as stays,
    count_if(has_extra_cleaning) as stays_with_extra_cleaning,
    cast(count_if(has_extra_cleaning) as double) / count(*) as attach_rate,
    sum(extra_revenue) as extra_cleaning_revenue
from stays
group by 1