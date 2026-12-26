select 1 from {{ ref('mart_zone_hour') }} where missing_feed<>(jobs is null) or jobs<0
