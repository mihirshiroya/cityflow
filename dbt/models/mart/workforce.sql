with capacity as (
 select zone,{{ local('h') }}::date as day,sum(online_minutes) online,sum(busy_minutes) busy
 from {{ ref('mart_supply') }} group by 1,2
), pay as (
 select zone,booking_date as day,sum(payouts+incentives) earnings from {{ ref('mart_request') }} group by 1,2
)
select *,busy/nullif(online,0) utilization,earnings*60/nullif(online,0) earnings_per_hour,true is_synthetic
from capacity full join pay using(zone,day)
