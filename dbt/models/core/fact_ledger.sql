with l as ({{ landing('ledger',"payload->>'entry_id'") }})
select p->>'request_id' request_id,p->>'entry_id' entry_id,p->>'category' category,
 p->>'currency' currency,(p->>'amount')::numeric(12,2) amount,
 (p->>'posted_at')::timestamptz posted,p->>'original_id' original_id,is_synthetic
from l
