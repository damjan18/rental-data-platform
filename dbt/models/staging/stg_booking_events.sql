{{ config(
    materialized='incremental',
    table_type='iceberg',
    incremental_strategy='merge',
    unique_key='event_id'
) }}

with source as (

    select * from {{ source('bronze', 'booking_events') }}
    {% if is_incremental() %}
    -- late events arrive up to a few days after they happen, so reprocess a short window
    where received_date >= (select date_add('day', -7, max(received_date)) from {{ this }})
    {% endif %}

),

deduplicated as (

    select
        *,
        row_number() over (partition by event_id order by received_date) as copy_number
    from source

)

select
    event_id,
    event_type,
    cast(from_iso8601_timestamp(event_ts) as timestamp(6)) as event_ts,
    received_date,
    reservation_id,
    channel,
    unit_id,
    {{ parse_flexible_date('check_in') }} as check_in,
    {{ parse_flexible_date('check_out') }} as check_out,
    adults,
    children,
    guest.guest_id as guest_id,
    to_hex(sha256(to_utf8(lower(guest.email)))) as guest_email_hash,
    coalesce(guest.country, 'unknown') as guest_country,
    pricing.currency as currency,
    cast(pricing.gross_amount as decimal(12, 2)) as gross_amount,
    cast(pricing.commission_amount as decimal(12, 2)) as commission_amount,
    cast(pricing.tourist_tax as decimal(12, 2)) as tourist_tax,
    cancellation_policy
from deduplicated
where copy_number = 1