with totals as (
 select booking_date,service,zone,count(*) requests,
 count(*) filter(where status='cancelled') cancelled,count(*) filter(where status='failed') failed,
 count(*) filter(where finished is null) open_count,
 count(*) filter(where status='completed' and promise is null) missing_promise,
 count(*) filter(where status='completed' and promise is not null) promised,
 count(*) filter(where status='completed' and finished<=promise) timely,
 sum(net_revenue) net_revenue,sum(contribution) contribution
 from {{ ref('mart_request') }} group by 1,2,3
)
select *,true is_synthetic,timely::numeric/nullif(promised,0) on_time,
 cancelled::numeric/nullif(requests,0) cancellation,contribution/nullif(net_revenue,0) margin,
 contribution/nullif(requests,0) per_request from totals
