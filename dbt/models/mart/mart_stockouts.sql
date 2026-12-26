select * from {{ ref('fact_stock') }} where available=0
