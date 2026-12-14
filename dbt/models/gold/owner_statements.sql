select
    owner_id,
    month,
    count(distinct unit_id) as units,
    sum(booked_nights) as booked_nights,
    round(sum(room_revenue), 2) as gross_room_revenue,
    round(sum(company_fee), 2) as management_fee,
    round(sum(maintenance_cost), 2) as maintenance_deductions,
    round(sum(owner_payout), 2) as payout
from {{ ref('kpi_monthly_unit') }}
group by 1, 2