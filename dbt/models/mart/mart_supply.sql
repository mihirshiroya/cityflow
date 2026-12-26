select zone,h,true is_synthetic,
 sum(minutes) filter(where state in ('available','assigned','busy')) online_minutes,
 coalesce(sum(minutes) filter(where state='busy'),0) busy_minutes
from {{ ref('rider_hour') }} group by zone,h
