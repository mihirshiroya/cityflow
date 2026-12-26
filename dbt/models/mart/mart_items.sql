select l.*,r.booking_date,r.zone from {{ ref('fact_line') }} l join {{ ref('fact_request') }} r using(request_id)
