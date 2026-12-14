-- two active reservations must never share a night in the same unit
select
    a.reservation_id,
    b.reservation_id as overlapping_reservation_id,
    a.unit_id
from {{ ref('reservations') }} a
join {{ ref('reservations') }} b
    on a.unit_id = b.unit_id
    and a.reservation_id < b.reservation_id
    and a.check_in < b.check_out
    and b.check_in < a.check_out
where a.status <> 'cancelled'
    and b.status <> 'cancelled'