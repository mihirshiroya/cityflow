select {{ local('posted') }}::date posting_date,category,currency,is_synthetic,sum(amount) amount
from {{ ref('fact_ledger') }} group by 1,2,3,4
