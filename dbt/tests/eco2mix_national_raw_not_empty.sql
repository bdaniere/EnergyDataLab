select count(*) as row_count
from {{ source('bronze', 'eco2mix_national_incremental') }}
having count(*) = 0
