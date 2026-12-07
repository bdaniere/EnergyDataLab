with hourly_values as (
    select
        _airbyte_raw_id,
        safe_cast(requested_start_date as date) as start_date,
        safe_cast(requested_end_date as date) as end_date,
        safe.parse_timestamp('%Y-%m-%dT%H:%M', json_value(hour), 'UTC') as measured_at
    from {{ source('bronze', 'open_meteo_lyon_raw') }}
    left join unnest(json_query_array(hourly, '$.time')) as hour on true
),
summary as (
    select
        _airbyte_raw_id,
        start_date,
        end_date,
        count(measured_at) as hours,
        count(distinct measured_at) as distinct_hours,
        min(measured_at) as first_hour,
        max(measured_at) as last_hour,
        countif(extract(minute from measured_at) != 0) as off_hour_count
    from hourly_values
    group by _airbyte_raw_id, start_date, end_date
)
select *
from summary
where start_date is null
   or end_date is null
   or date_diff(end_date, start_date, day) != 29
   or hours != 720
   or distinct_hours != 720
   or first_hour != timestamp(start_date, 'UTC')
   or last_hour != timestamp_sub(timestamp(date_add(end_date, interval 1 day), 'UTC'), interval 1 hour)
   or off_hour_count != 0
