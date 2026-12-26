with bookings as (
 select zone,service,date_trunc('hour',booked,'{{ env_var("CITYFLOW_TZ","Asia/Kolkata") }}') h,count(*) jobs
 from {{ ref('fact_request') }} group by 1,2,3
), grid as (
 select zone,service,(day+make_interval(hours=>i)) at time zone '{{ env_var("CITYFLOW_TZ","Asia/Kolkata") }}' h
 from {{ ref('dim_date') }} cross join {{ ref('dim_zone') }} cross join {{ ref('dim_service') }}
 cross join generate_series(0,23) i
)
select g.*,true is_synthetic,missing.service is not null missing_feed,
 case when missing.service is null then coalesce(jobs,0) end jobs
from grid g left join bookings using(zone,service,h)
left join ops.feed_gap missing using(zone,service,h)
