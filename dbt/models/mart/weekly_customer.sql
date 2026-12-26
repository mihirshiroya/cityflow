with weeks as (
 select day::timestamp at time zone '{{ env_var("CITYFLOW_TZ","Asia/Kolkata") }}' cutoff
 from {{ ref('dim_date') }} where extract(isodow from day)=1
)
select customer_id,cutoff,cutoff-max(finished) recency,count(*) frequency,
 sum(contribution) contribution,count(distinct service) services,true is_synthetic
from weeks join {{ ref('mart_request') }} on finished<cutoff and status='completed'
group by 1,2
