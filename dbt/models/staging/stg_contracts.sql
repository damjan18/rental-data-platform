select
    contract_id,
    unit_id,
    owner_id,
    package,
    cast(fee_pct as decimal(4, 2)) as fee_pct,
    includes_cleaning = 'True' as includes_cleaning,
    cast(valid_from as date) as valid_from,
    cast(nullif(valid_to, '') as date) as valid_to,
    valid_to = '' as is_current
from {{ source('bronze', 'contracts') }}