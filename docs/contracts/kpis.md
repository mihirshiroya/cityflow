# KPI dictionary

Use the configured pilot time zone and INR. Unless specified otherwise,
filter distinct submitted requests by local booking date, city, pickup zone
and service. Include unassigned requests. Show the data cutoff, last successful
refresh and open count alongside rates. Sum components under the current
filters before division. Zero denominator means NULL in SQL and blank in Power BI.
A complete feed with no activity gives zero counts. Missing feeds give NULL
and an explicit warning.

| Metric | Calculation and exceptions |
|---|---|
| Demand | Count distinct submissions, excluding quotes |
| Open | Submissions without a terminal outcome at cutoff |
| Cancellation rate | Cancelled requests / demand. Report failures as a separate count |
| On-time rate | Completions at or before original promise / completions with a promise. Count missing promises separately |
| Net revenue | Signed fares, fees and commissions less platform discounts and revenue refunds. Exclude merchant proceeds, taxes and tips pending finance review |
| Contribution | Net revenue less payouts, incentives, processing and other variable costs, including costs on cancelled requests |
| Margin | Contribution / net revenue |
| Contribution per request | Contribution / demand |
| Repeat 30d | Among customers whose first completion is at least 30 days before cutoff, count those with another completion within 30 days of the first / all eligible customers. Cohort by first completion time, across services unless explicitly filtered |
| Rider utilization | Busy minutes / online minutes by interval overlap with selected zone and hour. Online includes available, assigned and busy. Show pooled capacity only once |
| Earnings per online hour | Rider payouts and incentives including adjustments / online hours for the same rider and time period |

## Accounting

Store signed Decimal amounts as NUMERIC(12,2). Revenue increases contribution.
Discounts, refunds and costs reduce it. Each reversal links to the original
entry and offsets all or part of its amount with the opposite sign. Aggregate
by request before joining facts. Present expenses as positive after reversals.
Reconcile separately by local posting date, including late refunds.

## Report breakdowns

Show distinct requests affected by stockouts and pending required reviews
separately. Report stage delay from stage entry to exit or cutoff. Group
retention by first completion cohort and subsequent active period, and count
distinct customers by combination of completed services for overlap. Suppress
groups below the configured minimum of ten customers. Label shared supply and
separate forecasts from observed bookings by pickup zone and local hour.

Compare cancellation rates across matched zones against the first four complete
operating weeks. Report volumes, on-time rate and contribution per request.
Relative reduction equals the difference from baseline divided by baseline.
The 10% target is a pilot goal. Synthetic outcomes cannot establish impact.
