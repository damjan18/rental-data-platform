with stay_nights as (

    select
        r.reservation_id,
        cast(r.booked_at as date) as booked_on,
        cast(r.cancelled_at as date) as cancelled_on,
        cast(r.gross_amount as double) / r.nights as nightly_revenue,
        cast(n.night_ts as date) as night
    from {{ ref('reservations') }} r
    cross join unnest(
        sequence(
            cast(r.check_in as timestamp),
            cast(date_add('day', -1, r.check_out) as timestamp),
            interval '1' day
        )
    ) as n(night_ts)

),

snapshots as (

    select 'this_year' as period, date '{{ var("as_of_date") }}' as snapshot_date, 0 as years_back
    union all
    select 'last_year', date_add('year', -1, date '{{ var("as_of_date") }}'), 1

),

on_the_books as (

    select
        s.period,
        -- shift last year's stays forward one year so both periods line up on the same month
        date_add('year', s.years_back, date_trunc('month', sn.night)) as stay_month,
        count(*) as nights,
        sum(sn.nightly_revenue) as revenue
    from stay_nights sn
    cross join snapshots s
    where sn.booked_on <= s.snapshot_date
        and (sn.cancelled_on is null or sn.cancelled_on > s.snapshot_date)
        and sn.night > s.snapshot_date
        and sn.night <= date_add('day', 365, s.snapshot_date)
    group by 1, 2

),

pivoted as (

    select
        stay_month,
        coalesce(sum(nights) filter (where period = 'this_year'), 0) as nights_on_books,
        coalesce(sum(nights) filter (where period = 'last_year'), 0) as nights_on_books_last_year,
        coalesce(sum(revenue) filter (where period = 'this_year'), 0) as revenue_on_books,
        coalesce(sum(revenue) filter (where period = 'last_year'), 0) as revenue_on_books_last_year
    from on_the_books
    group by stay_month

)

select
    stay_month,
    nights_on_books,
    nights_on_books_last_year,
    round(revenue_on_books, 2) as revenue_on_books,
    round(revenue_on_books_last_year, 2) as revenue_on_books_last_year,
    round((revenue_on_books - revenue_on_books_last_year) / nullif(revenue_on_books_last_year, 0), 3) as revenue_pace_vs_last_year
from pivoted