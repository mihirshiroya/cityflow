select rider_id,zone,h,state,eligible,is_synthetic,
 extract(epoch from least(ends,h+interval '1 hour')-greatest(starts,h))/60 minutes
from {{ ref('fact_rider_interval') }}
cross join lateral generate_series(date_trunc('hour',starts,'{{ env_var("CITYFLOW_TZ","Asia/Kolkata") }}'),
 ends-interval '1 microsecond',interval '1 hour') h
