with r as ({{ landing('rider_interval',"payload->>'rider_id',payload->>'zone',payload->>'start'") }})
select p->>'rider_id' rider_id,p->>'zone' zone,p->>'state' state,p->'eligible' eligible,
 (p->>'start')::timestamptz starts,(p->>'end')::timestamptz ends,is_synthetic from r
