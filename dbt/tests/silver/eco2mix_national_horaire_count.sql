select count(*) as row_count
from {{ ref('eco2mix_national_horaire') }}
having count(*) != 720
