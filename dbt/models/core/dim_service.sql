select distinct service,is_synthetic from {{ ref('fact_request') }}
