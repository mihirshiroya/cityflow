with bounds as (
 select min(day) a from {{ ref('dim_date') }} where extract(isodow from day)=1
), periods as (
 select zone, (booking_date-a)/28 period,count(distinct booking_date) active_days,
 sum(requests) requests,sum(cancelled)/nullif(sum(requests),0) cancellation,
 sum(timely)/nullif(sum(promised),0) on_time,sum(contribution)/nullif(sum(requests),0) per_request
 from {{ ref('kpis') }} cross join bounds where booking_date>=a
 and a+28*((booking_date-a)/28+1)<=(select max(booking_date) from {{ ref('kpis') }})
 group by 1,2
)
select p.*,b.requests baseline_requests,b.cancellation baseline_cancellation,
 b.on_time baseline_on_time,b.per_request baseline_per_request,
 (b.cancellation-p.cancellation)/nullif(b.cancellation,0) reduction,true is_synthetic
from periods p join periods b using(zone) where b.period=0
