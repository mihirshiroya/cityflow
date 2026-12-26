select rider_id from (select *,lag(ends) over(partition by rider_id order by starts) prev from {{ ref('fact_rider_interval') }}) r
where starts>=ends or starts<prev
union all
select rider_id from {{ ref('rider_hour') }} where state!='offline' group by rider_id,h having sum(minutes)>60
