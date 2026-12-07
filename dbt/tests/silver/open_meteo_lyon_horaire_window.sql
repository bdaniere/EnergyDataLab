with snapshot as (
    select
        safe_cast(requested_start_date as date) as start_date,
        safe_cast(requested_end_date as date) as end_date
    from {{ source('bronze', 'open_meteo_lyon_raw') }}
)
select hourly.date_heure
from {{ ref('open_meteo_lyon_horaire') }} as hourly
cross join snapshot
where snapshot.start_date is null
   or snapshot.end_date is null
   or hourly.date_heure != timestamp_trunc(hourly.date_heure, hour)
   or hourly.date_heure < timestamp(snapshot.start_date)
   or hourly.date_heure >= timestamp(date_add(snapshot.end_date, interval 1 day))
