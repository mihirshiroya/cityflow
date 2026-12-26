{{ config(post_hook="revoke all on {{ this }} from public") }}
select * from {{ ref('fact_event') }} where event_type like 'review_%'
