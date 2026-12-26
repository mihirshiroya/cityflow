{% for table,keys in [('request','request_id'),('event','source,event_id'),('ledger','entry_id'),('stock','store,sku,observed'),('line','request_id,line_id'),('rider_interval','rider_id,zone,starts')] %}
select 1 from {{ ref('fact_' ~ table) }} group by {{ keys }} having count(*)>1 or not (row({{ keys }}) is not null)
union all
{% endfor %}
{% for t in ['line','ledger','event'] %}
select 1 from {{ ref('fact_' ~ t) }} f left join {{ ref('fact_request') }} r using(request_id) where r.request_id is null
union all
{% endfor %}
select 1 from {{ ref('fact_request') }} where zone is null or customer_id is null or booked is null
union all
select 1 from {{ ref('fact_ledger') }} l left join {{ ref('fact_ledger') }} o on o.entry_id=l.original_id
where l.amount is null or l.currency is distinct from 'INR' or (l.original_id is not null and o.entry_id is null)
