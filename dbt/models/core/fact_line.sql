with l as ({{ landing('basket_line',"payload->>'request_id',payload->>'line_id'") }})
select p->>'request_id' request_id,p->>'line_id' line_id,p->>'sku' sku,p->>'store' store,
 (p->>'quantity')::int quantity,(p->>'unit_price')::numeric(12,2) unit_price,is_synthetic from l
