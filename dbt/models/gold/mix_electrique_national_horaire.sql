{% set filieres = [
    'fioul', 'charbon', 'gaz', 'nucleaire', 'eolien', 'solaire',
    'hydraulique', 'bioenergies'
] %}

with production as (
    select
        *,
        {% for filiere in filieres %}
        {{ filiere }}_moyenne{% if not loop.last %} + {% endif %}
        {% endfor %}
            as production_totale_mw
    from {{ ref('eco2mix_national_horaire') }}
)
select
    date_heure,
    nb_quarts_heure,
    nb_quarts_heure_valides,
    consommation_moyenne as consommation_moyenne_mw,
    nb_mesures_consommation,
    consommation_moyenne is null as consommation_manquante,
    taux_co2_moyenne as taux_co2_moyen_g_kwh,
    nb_mesures_taux_co2,
    taux_co2_moyenne is null as taux_co2_manquant,
    production_totale_mw,
    production_totale_mw is null as production_totale_manquante,
    {% for filiere in filieres %}
    {{ filiere }}_moyenne as {{ filiere }}_moyenne_mw,
    nb_mesures_{{ filiere }},
    {{ filiere }}_moyenne is null as {{ filiere }}_manquant,
    safe_divide(100 * {{ filiere }}_moyenne, production_totale_mw) as part_{{ filiere }}_pourcent{% if not loop.last %},{% endif %}
    {% endfor %}
from production
