select
    consommation.date_heure,
    consommation.consommation_moyenne as consommation_moyenne_mw,
    consommation.nb_quarts_heure,
    consommation.nb_quarts_heure_valides,
    consommation.nb_mesures_consommation,
    consommation.consommation_moyenne is null as consommation_manquante,
    meteo.date_heure is null as heure_meteo_absente,
    meteo.latitude_grille,
    meteo.longitude_grille,
    meteo.temperature_c,
    meteo.temperature_c is null as temperature_manquante,
    meteo.vent_kmh,
    meteo.vent_kmh is null as vent_manquant,
    meteo.rayonnement_w_m2,
    meteo.rayonnement_w_m2 is null as rayonnement_manquant
from {{ ref('eco2mix_national_horaire') }} as consommation
left join {{ ref('open_meteo_lyon_horaire') }} as meteo
    on consommation.date_heure = meteo.date_heure
