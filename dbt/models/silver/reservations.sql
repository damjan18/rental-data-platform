with events as (

    select * from {{ ref('stg_booking_events') }}

),

aggregated as (

    select
        reservation_id,
        max_by(unit_id, event_ts) as unit_id,
        max_by(channel, event_ts) as channel,
        max_by(guest_id, event_ts) as guest_id,
        max_by(guest_email_hash, event_ts) as guest_email_hash,
        -- a country missing on one event can be recovered from another event of the same reservation
        coalesce(
            max_by(guest_country, event_ts) filter (where guest_country <> 'unknown'),
            'unknown'
        ) as guest_country,
        max_by(cancellation_policy, event_ts) as cancellation_policy,

        -- stay details come from the latest created/modified event
        max_by(check_in, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as check_in,
        max_by(check_out, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as check_out,
        max_by(adults, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as adults,
        max_by(children, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as children,
        max_by(gross_amount, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as gross_amount,
        max_by(commission_amount, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as commission_amount,
        max_by(tourist_tax, event_ts) filter (where event_type in ('booking_created', 'booking_modified')) as tourist_tax,

        min(event_ts) filter (where event_type = 'booking_created') as booked_at,
        max(event_ts) filter (where event_type = 'booking_cancelled') as cancelled_at,
        count_if(event_type = 'booking_modified') as modification_count,
        bool_or(event_type = 'booking_no_show') as is_no_show,
        max(event_ts) as last_event_at
    from events
    group by reservation_id

)

select
    reservation_id,
    unit_id,
    channel,
    guest_id,
    guest_email_hash,
    guest_country,
    cancellation_policy,
    check_in,
    check_out,
    date_diff('day', check_in, check_out) as nights,
    adults,
    children,
    gross_amount,
    commission_amount,
    tourist_tax,
    booked_at,
    date_diff('day', cast(booked_at as date), check_in) as lead_time_days,
    cancelled_at,
    case
        when cancelled_at is not null then 'cancelled'
        when is_no_show then 'no_show'
        else 'confirmed'
    end as status,
    modification_count,
    last_event_at
from aggregated