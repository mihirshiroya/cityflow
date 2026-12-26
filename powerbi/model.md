# Synthetic pilot import model

Use [the release guide](../docs/release.md) for Windows setup. Import only
the tables allowed by connection.pq with the reporting login. Rename
public_requests to mart_request. Import customer_groups and risk_groups for
city-level customer analysis. Never load individual customer, rider or
pharmacy review data.

## Calculated lookup tables

Add each definition using Modeling → New table. The pilot uses Asia/Kolkata.
Use the LocalTime and LocalDate fields generated in Power Query. Do not
apply local workstation time conversion to booking_date.

```dax
City = DISTINCT(mart_request[city])
Zone = DISTINCT(mart_request[zone])
Service = DISTINCT(mart_request[service])
BookingDate = CALENDAR(MIN(mart_request[booking_date]), MAX(mart_request[booking_date]))
CohortDate = DISTINCT(customer_groups[cohort_month])
TargetTime = DISTINCT(staffing[LocalTime])
```

Use active single-direction 1:* relationships from each lookup to these
fact fields. Remove automatic fact-to-fact relationships and disable auto
date/time. Mark BookingDate as a date table.

| Lookup | Fact columns |
|---|---|
| City[city] | city in every imported reporting table |
| Zone[zone] | zone in mart_request, workforce, mart_stockouts, mart_holds, mart_zone_hour, mart_supply, demand, staffing and baseline |
| Service[service] | service in mart_request, mart_zone_hour and demand |
| BookingDate[Date] | mart_request and mart_holds booking_date, workforce day, LocalDate in mart_stockouts, mart_zone_hour and mart_supply |
| CohortDate[cohort_month] | customer_groups cohort_month |
| TargetTime[LocalTime] | staffing and demand LocalTime |

Do not connect Access to the facts. Configure the RLS role in the release
guide. Restrict access to Viewers. The Access table filters itself and City.
Use separate target, cohort and booking slicers. Shared staffing, workforce,
inventory, review holds and city-level aggregates have no service breakdown.
Do not display them as service-specific metrics. Mark rates as percentages
and INR amounts as fixed decimal currency. Hide identifiers except request
ID for authorized drill-through. Never aggregate row percentages.
