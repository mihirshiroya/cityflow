with sequence as (
 select customer_id,finished,service,zone,
 row_number() over w as seq,lead(finished) over w next_job
 from {{ ref('mart_request') }} where status='completed'
 window w as (partition by customer_id order by finished,request_id)
), cutoff as (select max(updated) as t from {{ ref('fact_event') }})
select customer_id,finished first_job,{{ local('finished') }}::date cohort_date,service,zone,
 finished+interval '30 days'<=t eligible,
 case when finished+interval '30 days'<=t then coalesce(next_job<=finished+interval '30 days',false) end repeat_30,
 true is_synthetic
from sequence cross join cutoff where seq=1
