select count(*) as row_count
from {{ source('bronze', 'open_meteo_lyon_raw') }}
having count(*) != 1
