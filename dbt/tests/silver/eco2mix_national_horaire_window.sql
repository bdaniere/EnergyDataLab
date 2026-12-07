select date_heure
from {{ ref('eco2mix_national_horaire') }}
where date_heure != timestamp_trunc(date_heure, hour)
   or date_heure < timestamp(date_sub(current_date('UTC'), interval 30 day))
   or date_heure >= timestamp(current_date('UTC'))
