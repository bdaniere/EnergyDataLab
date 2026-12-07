select
    coalesce(silver.date_heure, gold.date_heure) as date_heure
from {{ ref('eco2mix_national_horaire') }} as silver
full outer join {{ ref('mix_electrique_national_horaire') }} as gold
    on silver.date_heure = gold.date_heure
where silver.date_heure is null or gold.date_heure is null
