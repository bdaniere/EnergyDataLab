select date_heure
from {{ ref('eco2mix_national_30j') }}
where date_heure < timestamp(date_sub(current_date('UTC'), interval 30 day))
   or date_heure >= timestamp(current_date('UTC'))
