with arrays as (
    select
        latitude,
        longitude,
        utc_offset_seconds,
        json_query_array(hourly, '$.time') as hours,
        json_query_array(hourly, '$.temperature_2m') as temperatures,
        json_query_array(hourly, '$.wind_speed_10m') as winds,
        json_query_array(hourly, '$.shortwave_radiation') as radiation
    from {{ source('bronze', 'open_meteo_lyon_raw') }}
),
validated as (
    select
        *,
        if(
            utc_offset_seconds = 0
            and array_length(hours) > 0
            and array_length(hours) = array_length(temperatures)
            and array_length(hours) = array_length(winds)
            and array_length(hours) = array_length(radiation),
            hours,
            error('Invalid Open-Meteo time zone or hourly array lengths')
        ) as valid_hours
    from arrays
)
select
    parse_timestamp('%Y-%m-%dT%H:%M', json_value(hour), 'UTC') as date_heure,
    latitude as latitude_grille,
    longitude as longitude_grille,
    cast(json_value(temperatures[offset(position)]) as numeric) as temperature_c,
    cast(json_value(winds[offset(position)]) as numeric) as vent_kmh,
    cast(json_value(radiation[offset(position)]) as numeric) as rayonnement_w_m2
from validated
cross join unnest(valid_hours) as hour with offset as position
