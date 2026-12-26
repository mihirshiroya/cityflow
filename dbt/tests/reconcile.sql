select 1 where (select count(*) from {{ ref('mart_request') }}) <>
 (select count(*) from {{ ref('fact_event') }} where event_type='submitted')
or (select sum(contribution) from {{ ref('mart_request') }}) is distinct from
 (select sum(amount) from {{ ref('fact_ledger') }} where category not in ('merchant_proceeds','tax','tip'))
or (select sum(amount) from {{ ref('mart_ledger_daily') }}) is distinct from
 (select sum(amount) from {{ ref('fact_ledger') }})
