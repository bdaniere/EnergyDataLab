select _airbyte_raw_id
from {{ source('bronze', 'open_meteo_lyon_raw') }}
where coalesce(array_length(json_query_array(hourly, '$.time')), 0) != 720
   or coalesce(array_length(json_query_array(hourly, '$.temperature_2m')), 0) != 720
   or coalesce(array_length(json_query_array(hourly, '$.wind_speed_10m')), 0) != 720
   or coalesce(array_length(json_query_array(hourly, '$.shortwave_radiation')), 0) != 720
