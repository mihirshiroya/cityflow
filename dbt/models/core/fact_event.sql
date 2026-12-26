select e.source,e.event_id,e.request_id,e.is_synthetic,
 payload->>'event_type' event_type,payload->>'reason' reason,payload->>'rider_id' rider_id,
 (payload->>'event_time_utc')::timestamptz occurred,
 (payload->>'ingested_at')::timestamptz ingested,
 (payload->>'source_updated_at')::timestamptz updated
from staging.events e join {{ ref('stg_request') }} using(request_id)
where p->'valid' @> jsonb_build_array(jsonb_build_array(e.source,e.event_id))
