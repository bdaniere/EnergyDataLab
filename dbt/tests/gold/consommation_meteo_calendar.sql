select
    coalesce(consommation.date_heure, gold.date_heure) as date_heure
from {{ ref('eco2mix_national_horaire') }} as consommation
full outer join {{ ref('consommation_nationale_meteo_lyon') }} as gold
    on consommation.date_heure = gold.date_heure
where consommation.date_heure is null or gold.date_heure is null
