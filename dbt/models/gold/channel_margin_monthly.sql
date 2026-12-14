select
    date_trunc('month', night) as month,
    channel,
    count(*) as booked_nights,
    count(distinct reservation_id) as reservations,
    sum(room_revenue) as room_revenue,
    sum(channel_commission) as channel_commission,
    sum(company_fee) as company_fee,
    sum(company_fee) - sum(channel_commission) as company_margin,
    (sum(company_fee) - sum(channel_commission)) / nullif(sum(room_revenue), 0) as company_margin_pct
from {{ ref('unit_nights') }}
where night_status = 'booked'
    and is_past
group by 1, 2