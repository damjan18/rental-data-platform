with nights as (

    select
        unit_id,
        owner_id,
        neighborhood,
        unit_type,
        date_trunc('month', night) as month,
        count_if(night_status <> 'owner_block') as available_nights,
        count_if(night_status = 'booked') as booked_nights,
        sum(room_revenue) as room_revenue,
        sum(channel_commission) as channel_commission,
        sum(company_fee) as company_fee
    from {{ ref('unit_nights') }}
    where is_past
    group by 1, 2, 3, 4, 5

),

cleaning as (

    select
        unit_id,
        date_trunc('month', cleaning_date) as month,
        sum(cast(cost as double)) as cleaning_cost,
        sum(cast(guest_charge as double)) as extra_cleaning_revenue
    from {{ ref('stg_cleanings') }}
    group by 1, 2

),

maintenance as (

    select
        unit_id,
        date_trunc('month', cast(opened_at as date)) as month,
        sum(cast(cost as double)) as maintenance_cost
    from {{ ref('stg_maintenance_tickets') }}
    group by 1, 2

)

select
    n.unit_id,
    n.owner_id,
    n.neighborhood,
    n.unit_type,
    n.month,
    n.available_nights,
    n.booked_nights,
    cast(n.booked_nights as double) / nullif(n.available_nights, 0) as occupancy,
    n.room_revenue / nullif(n.booked_nights, 0) as adr,
    n.room_revenue / nullif(n.available_nights, 0) as revpar,
    n.room_revenue,
    n.channel_commission,
    n.company_fee,
    coalesce(c.extra_cleaning_revenue, 0) as extra_cleaning_revenue,
    coalesce(c.cleaning_cost, 0) as cleaning_cost,
    n.company_fee
        - n.channel_commission
        + coalesce(c.extra_cleaning_revenue, 0)
        - coalesce(c.cleaning_cost, 0) as company_net_revenue,
    coalesce(m.maintenance_cost, 0) as maintenance_cost,
    n.room_revenue - n.company_fee - coalesce(m.maintenance_cost, 0) as owner_payout
from nights n
left join cleaning c
    on c.unit_id = n.unit_id
    and c.month = n.month
left join maintenance m
    on m.unit_id = n.unit_id
    and m.month = n.month