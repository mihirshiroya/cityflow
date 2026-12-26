with totals as (
 select request_id,
 sum(amount) filter(where category in ('fare','fee','commission','platform_discount','revenue_refund')) net_revenue,
 -sum(amount) filter(where category='payout') payouts,
 -sum(amount) filter(where category='incentive') incentives,
 -sum(amount) filter(where category='processing') processing,
 -sum(amount) filter(where category='other_variable') other_costs
 from {{ ref('fact_ledger') }} group by request_id
), costs as (
 select r.*,coalesce(net_revenue,0) net_revenue,coalesce(payouts,0) payouts,
 coalesce(incentives,0) incentives,coalesce(processing,0) processing,coalesce(other_costs,0) other_costs
 from {{ ref('fact_request') }} r left join totals using(request_id)
)
select *,net_revenue-payouts-incentives-processing-other_costs contribution,
 extract(epoch from coalesce(finished,current_timestamp)-booked)/60 elapsed_minutes
from costs
