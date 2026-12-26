# Desktop import model

For general viewers use GetMart("public_requests") renamed to mart_request and only tables granted to cityflow_report. Use risk_groups for risk counts. The detailed import below is for authorized model authors only.

Create text parameters Server and Database for the PostgreSQL endpoint and
cityflow database. Use a read-only reporting login. Paste connection.pq into
a blank query called GetMart. Invoke GetMart("mart_request") and repeat for
mart_zone_hour, mart_supply, workforce, mart_stockouts, mart_holds, mart_items,
cohorts, weekly_customer, baseline and the published score tables. Accept only
this single-city pilot. Replace the constant city on every feed before expansion.
Exclude reason, customer and rider identifiers from general viewer extracts.
Import restricted customer aggregates separately. Never import core review details.

Build distinct lookup tables. Use active single-direction 1:* relationships
from City[city] to every fact, Zone[zone] and Service[service] to matching
columns only. Rename stock store to zone for this pilot. Connect BookingDate
to booking_date and local demand day. Connect separate CohortDate to cohort_date,
PostingDate to posting_date for finance, SnapshotDate to cutoff day and TargetDate
to forecast target day. Derive local days in Asia/Kolkata before stripping offsets.
Keep pooled supply independent of Service. Never relate facts directly.

Create each line of measures.dax as a separate measure. Set currency to INR,
percentages to one decimal and IDs to do not summarize. Hide underlying ratio
columns. Compare each service and grand total with compare.sql for both ranges.
Check drill-through request IDs against the detail result.

Define dynamic RLS on City using a secured Access table of authorized UPN/city pairs.
Filter Access by [UPN] = USERPRINCIPALNAME() and City by
CONTAINS(Access, Access[UPN], USERPRINCIPALNAME(), Access[city], City[city]).
No mapping grants no rows. Distribute through Viewer only, without Build or
reshare rights. Save CityFlow.pbix in the controlled Windows workspace.

For the restricted aggregate-only page, import customer_groups and risk_groups.
Use metric = retention for the cohort matrix, repeat for the mature cohort
chart and overlap for the service combination bars. Divide the summed customer
count by the summed denominator within a single metric and week. Disable
matrix totals across weeks and combinations. This pilot exposes monthly
cohorts at city level only. Do not imply zone or service filters apply there.
