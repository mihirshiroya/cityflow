select distinct rider_id,is_synthetic from {{ ref('fact_rider_interval') }}
