with turnovers as (

    select
        c.unit_id,
        c.cleaning_date,
        c.cleaner_id,
        c.duration_min,
        s.standard_minutes,
        c.duration_min < 0.85 * s.standard_minutes as is_rushed
    from {{ ref('stg_cleanings') }} c
    join {{ ref('stg_units') }} u on u.unit_id = c.unit_id
    join {{ ref('cleaning_standards') }} s on s.unit_type = u.unit_type
    where c.cleaning_type = 'turnover'

),

daily_load as (

    select cleaning_date, count(*) as cleanings_that_day
    from {{ ref('stg_cleanings') }}
    group by 1

),

reviewed_stays as (

    select
        r.reservation_id,
        r.unit_id,
        r.channel,
        r.check_in,
        v.cleanliness_score,
        v.overall_score
    from {{ ref('reservations') }} r
    join {{ ref('stg_reviews') }} v on v.reservation_id = r.reservation_id

),

matched as (

    select
        rs.*,
        t.cleaning_date,
        t.cleaner_id,
        t.duration_min,
        t.standard_minutes,
        t.is_rushed,
        row_number() over (partition by rs.reservation_id order by t.cleaning_date desc) as rn
    from reviewed_stays rs
    join turnovers t
        on t.unit_id = rs.unit_id
        and t.cleaning_date <= rs.check_in
        and t.cleaning_date >= date_add('day', -30, rs.check_in)

)

select
    m.reservation_id,
    m.unit_id,
    m.channel,
    m.check_in,
    m.cleaning_date as last_cleaning_date,
    m.cleaner_id,
    m.duration_min,
    m.standard_minutes,
    m.is_rushed,
    d.cleanings_that_day,
    m.cleanliness_score,
    m.overall_score
from matched m
join daily_load d on d.cleaning_date = m.cleaning_date
where m.rn = 1