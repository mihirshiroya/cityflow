select d::date as day,true is_synthetic from
(select min(booking_date) a,max(booking_date) b from {{ ref('fact_request') }}) bounds,
generate_series(a,b,interval '1 day') d
