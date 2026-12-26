select distinct zone,is_synthetic from {{ ref('fact_request') }}
