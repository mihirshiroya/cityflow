with ranges(a,b) as (values(date '2025-01-01',date '2025-02-01'),(date '2025-04-01',date '2025-07-01'))
select a,b,service,count(*) requests,sum(net_revenue) revenue,sum(contribution) contribution,
 sum(contribution)/nullif(sum(net_revenue),0) margin,
 count(*) filter(where status='cancelled')::numeric/count(*) cancellation,
 count(*) filter(where status='completed' and finished<=promise)::numeric/
 nullif(count(*) filter(where status='completed' and promise is not null),0) on_time
from ranges join mart.public_requests on booking_date>=a and booking_date<b
group by a,b,rollup(service) order by a,service;

select booking_date,service,request_id,net_revenue,contribution from mart.public_requests
where booking_date between '2025-01-01' and '2025-01-31' or booking_date between '2025-04-01' and '2025-06-30'
order by booking_date,service,request_id;
