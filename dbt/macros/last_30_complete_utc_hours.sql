{% macro last_30_complete_utc_hours() %}
select hour_start
from unnest(generate_timestamp_array(
    timestamp(date_sub(current_date('UTC'), interval 30 day)),
    timestamp_sub(timestamp(current_date('UTC')), interval 1 hour),
    interval 1 hour
)) as hour_start
{% endmacro %}
