select
    ticket_id,
    unit_id,
    reservation_id,
    category,
    cast(from_iso8601_timestamp(opened_at) as timestamp) as opened_at,
    cast(from_iso8601_timestamp(resolved_at) as timestamp) as resolved_at,
    cast(cost as decimal(10, 2)) as cost,
    paid_by
from {{ source('bronze', 'maintenance_tickets') }}