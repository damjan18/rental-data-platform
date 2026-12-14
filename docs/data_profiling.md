# Bronze data profiling

Checks run in Athena on `rentals_bronze.booking_events` before building silver layer.

| Check                                           | Rows | How silver handles it                                                     |
| ----------------------------------------------- | ---- | ------------------------------------------------------------------------- |
| Total events                                    | 7237 |                                                                           |
| Duplicate `event_id`                            | 150  | Deduplicate on `event_id`, keep first recived copy                        |
| `check_in` / `check_out` in `DD.MM.YYYY` format | 70   | Parse both ISO and `DD.MM.YYYY` formats                                   |
| Missing `guest.country`                         | 174  | Set to `unknown`, flagged by a test                                       |
| Late events (recived after event date)          | 283  | Incremental loads filter on `event_ts`, with a lookback on `recived_date` |

## Queries

````sql
-- duplicates
SELECT count(*) FROM (
  SELECT event_id FROM booking_events GROUP BY event_id HAVING count(*) > 1
);

-- bad date format
SELECT count(*) FROM booking_events WHERE check_in NOT LIKE '____-__-__';

-- missing country
SELECT count(*) FROM booking_events WHERE guest.country IS NULL;

-- late events
SELECT count(*) FROM booking_events
WHERE date(from_iso8601_timestamp(event_ts)) <> received_date;
​```
````
