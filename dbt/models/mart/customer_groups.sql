-- Fixed aggregate grains prevent drill-through to customer identifiers.
with activity as (
 select c.customer_id,date_trunc('month',c.cohort_date)::date cohort_month,
 floor(extract(epoch from r.finished-c.first_job)/604800)::int elapsed_week,
 r.service,c.eligible,c.repeat_30
 from {{ ref('cohorts') }} c join {{ ref('mart_request') }} r using(customer_id)
 where r.status='completed'
), customers as (
 select customer_id,cohort_month,string_agg(distinct service,', ' order by service) services,
 bool_or(eligible) eligible,bool_or(repeat_30) repeated
 from activity group by 1,2
), sizes as (
 select cohort_month,count(*) members from customers group by 1
), grouped as (
 select 'retention' metric,cohort_month,elapsed_week,null::text services,
 count(distinct customer_id) customers,members denominator
 from activity join sizes using(cohort_month) group by 2,3,members
 union all
 select 'repeat',cohort_month,null,null,count(*) filter(where repeated),count(*)
 from customers where eligible group by 2
 union all
 select 'overlap',cohort_month,null,services,count(*),null
 from customers group by 2,4
)
select *,true is_synthetic from grouped
where customers >= {{ env_var('CITYFLOW_MIN_CUSTOMERS','10') | int }}
and (denominator is null or customers=denominator
 or denominator-customers >= {{ env_var('CITYFLOW_MIN_CUSTOMERS','10') | int }})
