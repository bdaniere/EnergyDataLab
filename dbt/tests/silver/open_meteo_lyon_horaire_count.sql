select count(*) as row_count
from {{ ref('open_meteo_lyon_horaire') }}
having count(*) != 720
