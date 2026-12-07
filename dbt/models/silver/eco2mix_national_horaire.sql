{% set metrics = [
    'consommation', 'prevision_j1', 'prevision_j', 'fioul', 'charbon', 'gaz',
    'nucleaire', 'eolien', 'solaire', 'hydraulique', 'pompage', 'bioenergies',
    'ech_physiques', 'taux_co2'
] %}

with hours as (
    {{ last_30_complete_utc_hours() }}
),
quarter_hours as (
    select
        *,
        timestamp_trunc(date_heure, hour) as hour_start,
        timestamp_trunc(date_heure, minute) = date_heure
            and extract(minute from date_heure) in (0, 15, 30, 45) as is_quarter_hour
    from {{ ref('eco2mix_national_30j') }}
)
select
    hours.hour_start as date_heure,
    count(quarter_hours.date_heure) as nb_quarts_heure,
    countif(quarter_hours.is_quarter_hour) as nb_quarts_heure_valides,
    {% for metric in metrics %}
    count(quarter_hours.{{ metric }}) as nb_mesures_{{ metric }},
    case
        when count(quarter_hours.date_heure) = 4
            and countif(quarter_hours.is_quarter_hour) = 4
            and count(quarter_hours.{{ metric }}) = 4
        then avg(cast(quarter_hours.{{ metric }} as numeric))
    end as {{ metric }}_moyenne{% if not loop.last %},{% endif %}
    {% endfor %}
from hours
left join quarter_hours on hours.hour_start = quarter_hours.hour_start
group by hours.hour_start
