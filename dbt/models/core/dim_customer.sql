select distinct customer_id,is_synthetic from {{ ref('fact_request') }}
