-- returns rows that break the rule; the test passes when it returns nothing
select event_id, check_in, check_out
from {{ ref('stg_booking_events') }}
where check_out <= check_in