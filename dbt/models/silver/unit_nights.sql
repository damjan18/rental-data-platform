with calendar as (

    -- Athena's sequence() only accepts timestamps, so build timestamps and cast to date
    select cast(ts as date) as night
    from unnest(
        sequence(
            timestamp '{{ var("calendar_start") }} 00:00:00',
            timestamp '{{ var("calendar_end") }} 00:00:00',
            interval '1' day
        )
    ) as t(ts)

),
unit_calendar as (

    select
        u.unit_id,
        u.owner_id,
        u.neighborhood,
        u.unit_type,
        c.night
    from {{ ref('stg_units') }} u
    cross join calendar c
    where c.night >= u.listed_since

),

stays as (

    select
        reservation_id,
        unit_id,
        channel,
        guest_country,
        check_in,
        check_out,
        cast(gross_amount as double) / nights as nightly_revenue,
        cast(commission_amount as double) / nights as nightly_commission
    from {{ ref('reservations') }}
    where status <> 'cancelled'

)

select
    uc.unit_id,
    uc.owner_id,
    uc.neighborhood,
    uc.unit_type,
    uc.night,
    case
        when s.reservation_id is not null then 'booked'
        when b.unit_id is not null then 'owner_block'
        else 'available'
    end as night_status,
    s.reservation_id,
    s.channel,
    s.guest_country,
    coalesce(s.nightly_revenue, 0) as room_revenue,
    coalesce(s.nightly_commission, 0) as channel_commission,
    c.package,
    cast(c.fee_pct as double) as fee_pct,
    coalesce(s.nightly_revenue, 0) * cast(c.fee_pct as double) as company_fee,
    uc.night < date '{{ var("as_of_date") }}' as is_past
from unit_calendar uc
left join stays s
    on s.unit_id = uc.unit_id
    and uc.night >= s.check_in
    and uc.night < s.check_out
left join {{ ref('stg_owner_blocks') }} b
    on b.unit_id = uc.unit_id
    and uc.night >= b.start_date
    and uc.night < b.end_date
left join {{ ref('stg_contracts') }} c
    on c.unit_id = uc.unit_id
    and uc.night >= c.valid_from
    and (c.valid_to is null or uc.night <= c.valid_to)