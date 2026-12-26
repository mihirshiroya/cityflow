# CityFlow report build and acceptance plan

Use synced local date, city, pickup zone and service slicers for compatible
facts only. Show open jobs, data cutoff, last successful warehouse publication,
Power BI refresh time and a synthetic-data banner on each page. Show undefined
ratios as blanks. Warn when the cutoff is stale. Mark pooled capacity as shared.

## 1 · Business performance — city manager and finance

Plot Net Revenue, Contribution and Margin % by booking_date. Show demand,
Contribution per Request and matched-zone baseline counts beside the chart.
Drill service to a waterfall from net revenue through negative payouts,
incentives, processing and other costs to contribution. Drill again to request
ID, status, cost components and booking date. Use posting date only for the
separate daily ledger reconciliation view.

## 2 · Operations — operations lead and rider manager

Plot Open Jobs, Cancellation %, Failed, Missing Promise and On Time % by
service. Show Hourly Earnings and Utilization by zone and day, unaffected by
service. Count zero-availability snapshots and sum review holds. Drill open
jobs to status, elapsed minutes, time since changed, ETA and original promise.
Keep pharmacy outcomes and review reasons in the restricted operations model.
Mask detailed pharmacy status on the general report.

## 3 · Customers — growth analyst

Use cohort month rows and elapsed week columns for retained customers divided
by starting cohort size. Chart Repeat 30d by eligible cohort. Show distinct
customer counts by service combination and a separate risk-band chart by
prediction cutoff. Use cohort date and snapshot date independently. Disable
detail drill and underlying-data export. Suppress all cells below ten distinct
customers, including after slicers. Suppress complementary cells if totals
would reveal a small group. Publish only preaggregated protected groups to
general viewers. Restrict individual cohort measures to authorized analysts.

## 4 · Geographic demand — operations lead

Join approved zone polygons by zone code in a shape map. Until geometry is
available use a zone bar chart. Shade weekday × local hour by summed jobs,
leaving missing feeds blank. Drill zone to the next 24 target hours and plot
forecast jobs by service above pooled riders needed, scheduled and gap. Do
not sum scheduled supply across services.

## Acceptance

Test Viewer accounts mapped to pilot, another city and no city, both in
Desktop and Service. Compare totals and detail IDs to compare.sql. Attempt
export, drill, tooltip, cross-filter, Analyze in Excel and direct dataset
access. Check counts of 9 and 10 at every permitted grouping. Verify no
restricted detail or disallowed city escapes. Record roles, refresh time,
expected and actual totals, screenshots and reviewer approval before release.

For page 3 group risk scores by target month and version. Compare the top
decile against the remainder using the protected risk_groups table. Never
interpret a recency percentile as a probability. For page 4 use staffing
by zone and target, with demand scores filtered by service separately.
Scheduled supply repeats the last observed day in this synthetic pilot.
Use price_scenario only for offline review. Flagged rows use base price.
