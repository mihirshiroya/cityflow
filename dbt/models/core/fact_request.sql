select request_id, is_synthetic, 'pilot'::text city,
 p->>'customer_id' customer_id,p->>'service' service,p->>'pickup_zone' zone,
 p->>'destination_zone' destination_zone,p->>'rider' rider_id,p->>'status' status,
 p->>'reason' reason,(p->>'attempts')::int attempts,(p->>'distance_km')::numeric distance_km,
 (p->>'booked')::timestamptz booked,(p->>'changed')::timestamptz changed,
 {{ local("(p->>'booked')::timestamptz") }}::date booking_date,
 (p->>'original_promise')::timestamptz promise,(p->>'finished')::timestamptz finished,
 (p->>'eta')::timestamptz eta,(p->>'missed_window')::boolean missed_window
from {{ ref('stg_request') }}
