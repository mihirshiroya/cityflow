select zone,booking_date,count(*) filter(where status='review_required') holds,true is_synthetic
from {{ ref('fact_request') }} where service='pharmacy' group by 1,2
