select *
from {{ source('bronze', 'eco2mix_national_incremental') }}
where date_heure >= timestamp(date_sub(current_date('UTC'), interval 30 day))
  and date_heure < timestamp(current_date('UTC'))
qualify row_number() over (
    partition by date_heure
    order by _airbyte_extracted_at desc, _airbyte_raw_id desc
) = 1
