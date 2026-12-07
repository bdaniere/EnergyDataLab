select count(*) as row_count
from {{ ref('eco2mix_national_30j') }}
having count(*) = 0
