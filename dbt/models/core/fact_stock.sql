with s as ({{ landing('stock_snapshot',"payload->>'store',payload->>'sku',payload->>'at'") }})
select p->>'store' store,p->>'sku' sku,(p->>'at')::timestamptz observed,
 (p->>'available')::int available,(p->>'reserved')::int reserved,is_synthetic from s
