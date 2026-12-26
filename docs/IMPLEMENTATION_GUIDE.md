# CityFlow implementation guide (14 steps)
Read AGENTS.md first. Track progress only in docs/PROGRESS.md.

Architecture
simulator ─► raw (immutable batches) ─► staging (dedupe) ─► Python validator
                                                              ├─► ops.exception_queue
                                                              ▼
                                   core (facts, dims) ─► mart ─► Power BI
                                                           └──► ml (scores) ─► mart ─► Power BI


Repository layout
cityflow/
├── AGENTS.md CLAUDE.md README.md .env.example docker-compose.yml pyproject.toml
├── config/settings.yml
├── docs/            PRD, guide, progress, decisions, contracts/, runbook
├── sql/init/        schema and table DDL
├── src/cityflow/    config.py, db.py, simulator/, ingest/, validate/, ml/, pricing/, run_pipeline.py
├── dbt/             models/{staging,core,mart}, macros/, tests/, seeds/
├── powerbi/         measures.dax, model.md, pages.md, CityFlow.pbix
└── tests/           unit/, integration/, golden/


PRD coverage
PRD item                                                                          Steps

R1 bike, R2 grocery, R3 pharmacy, R4 courier                                      2, 4, 6

R5 workforce                                                                      4, 7, 8

R6 tracking, exceptions                                                           5, 6

Metric definitions, reconciliation                                                2, 9, 10

Four report pages, access control                                                 10, 11

ETA, demand, riders, customer risk, pricing                                       12, 13

Release, monitoring, handover                                                     14

The PRD's 8-week schedule assumes three people working in parallel. Treat steps as order, not as time
estimates.
Weeks 1–3 ≈ Steps 1–7, weeks 4–5 ≈ Steps 8–11, weeks 6–8 ≈ Steps 12–14.


## Step 1: Project scaffold
Goal: A clean repo where the database starts and tests run.
Depends on: nothing.
Tasks
 1. Create the layout above, git init, .gitignore (.env, data dumps, dbt/target, model binaries).
 2. docker-compose.yml with PostgreSQL 16 and a named volume.
 3. pyproject.toml with pinned versions; virtual environment.
 4. config/settings.yml holding every value in DECISIONS.md; config.py loads and validates it.
 5. db.py connection helper; dbt project that connects. Add a generate_schema_name macro so schemas are
    named exactly staging, core, mart.
 6. README with setup commands for Windows and Linux/macOS.
Verify: docker compose up -d, pytest -q, dbt debug --project-dir dbt all succeed from a fresh clone.
Don't: add an API server, frontend or orchestration framework.


## Step 2: Contracts and business rules (PRD pages 2–3)
Goal: Agree on meanings before any table exists.





Depends on: 1.
Tasks
1. docs/contracts/events.md + JSON Schema: event_id, request_id, source, service, event_type,
       event_time_utc, source_updated_at, ingested_at, rider_id?, reason?, payload.
2. docs/contracts/state_machines.md: allowed transitions per service.
Service         Normal path                                          Extras

Bike            submitted → driver_assigned → driver_arrived →       driver_unassigned → driver_assigned (same
                trip_started → completed                             request)

Grocery         submitted → stock_reserved → picking_started →       substitution_applied; cancel releases stock once
                picked → driver_assigned → picked_up → completed

Pharmacy        submitted → review_required / review_not_required    review_rejected → failed, never picked_up
                → review_approved → driver_assigned → picked_up
                → completed

Courier         submitted → driver_assigned → pickup_scanned →       handoff_failed → handoff_retried (same request);
                handed_off → completed                               missed-window flag

3. Terminal outcomes: completed, cancelled, failed. Open requests stay visible. Refunds are ledger entries
       and never reopen a request.
4. Separate records for quotes (not requests), catalog views, basket lines and stock. The original promised
       finish is immutable; ETA changes are new values.
5. docs/contracts/kpis.md: each metric's numerator, denominator, date field, filters and null behaviour.
   – Demand = submitted requests, including unassigned.
   – Cancellation rate = cancelled / submissions. Failed reported separately.
   – On-time = completions at or before the original promise / completions with a promise. Missing
          promises shown separately.
       – Contribution = net revenue − payouts − incentives − processing − other variable costs (including
          costs on cancelled jobs). Margin = contribution / net revenue. Per request = contribution /
          submissions.
       – Repeat 30d = first-time customers completing again (any service) within 30 days of first completion /
          first-time customers with a full 30 days of follow-up.
       – Utilization = busy / online minutes. Earnings per online hour = (payouts + incentives) / online hours.
6. Ledger sign convention: each posting is signed by its effect on contribution (revenue +,
       discounts/refunds/costs −). Reversals link to the original entry.
7. Date rules: request metrics use local booking date and pickup zone; cohorts use completion time;
       accounting reconciliation uses posting date.
Verify: every PRD metric and R1–R6 has a written rule; [HUMAN] approval of contracts and DECISIONS.md.
Don't: write pipeline code yet.


## Step 3: Database schemas and raw layer
Goal: Storage with constraints.
Depends on: 2.
Tasks
1. Schemas raw, staging, core, mart, ops, ml.
2. raw.event_batch (batch_id, source, load_time) and append-only raw.event (full JSON); raw tables for
       ledger, rider intervals, basket lines, stock snapshots, catalog views, quotes.
3. ops.checkpoint, ops.exception_queue (reason, source reference, payload, time), ops.pipeline_run.
4. Re-runnable init script. Block UPDATE/DELETE on raw tables.
Verify: pytest tests/integration/test_schema.py (init runs twice safely; raw updates rejected).
Don't: deduplicate in raw; raw keeps what arrived.







## Step 4: Synthetic data and golden fixtures (PRD page 4)
Goal: Realistic test data and a tiny dataset with hand-calculated answers.
Depends on: 3.
Tasks
1. Seeded generator: six months, five zones, all four services, peaks, quiet and zero-demand hours, repeat
    customers, pseudonymous IDs.
2. Golden fixtures (small, hand-written) with expected.yml:
   – duplicate event, bike reassignment, midnight-crossing shift, partial refund
   – rejected prescription, cancelled grocery basket, courier retry and missed window
   – late event after delivery, impossible transition
3. Worked example fixture: 10 submissions (8 completed, 2 cancelled, 7 of 8 on time); 100 retained fees,
    10 discounts, 5 refunds, 60 payouts, 8 other costs.
4. Reference rules in the simulator: atomic stock reservation (UPDATE … WHERE available >= qty), release
    exactly once; pharmacy dispatch blocked until approval.
Verify: same seed gives identical output; pytest tests/integration/test_stock.py runs two concurrent
reservations of the last unit and exactly one succeeds; unapproved pharmacy dispatch is refused.
Don't: generate expected values by running the code under test.


## Step 5: Ingestion, deduplication, replay
Goal: Loading that is safe to repeat.
Depends on: 4.
Tasks
1. Land each batch immutably with source, batch ID, load time.
2. Read by source_updated_at from checkpoint minus the replay window (D7).
3. Deduplicate on (source, event_id). Same key with a different payload → exception.
4. Schema failures → exception queue, rest of batch continues.
5. Advance the checkpoint only after rebuild and validation succeed (Step 6 hooks in here).
Verify: pytest tests/integration/test_ingest.py: loading a batch twice leaves totals unchanged; a forced
failure leaves the checkpoint unmoved.
Don't: use ingestion time as event time.


## Step 6: Request state rebuild and validation (R1–R6)
Goal: Correct current state per request from unordered events.
Depends on: 5.
Tasks
1. Pure Python state machine from the Step 2 contracts.
2. Rebuild each affected request in event-time order with a stable tie-break.
3. Impossible transition → exception with reason and source reference.
4. A closed request never becomes open (D10). Late events are kept and auditable.
5. Retain all assignment attempts; final rider is separate. Keep cancellation reason, elapsed time, ETA.
Verify: pytest tests/unit/test_state_machine.py tests/integration/test_workflows.py with one named test
for each of R1, R2, R3, R4, R6. (R5 is in Step 7.)
Don't: silently drop bad events.


## Step 7: Core warehouse (PRD page 4)
Goal: Trustworthy facts and dimensions.
Depends on: 6.





Build with these grains

Table                                                    One row per

fact_request                                             request

fact_event                                               source event transition

fact_line                                                request + line ID

fact_stock                                               store + SKU + timestamp

fact_ledger                                              ledger entry ID (signed, with currency, posting time, reversal
                                                         link)

fact_rider_interval                                      uninterrupted rider state per rider, zone, start (end time,
                                                         service eligibility)

dim_date, dim_zone, dim_service, dim_customer,           member
dim_rider

Tasks: dbt staging and core models; tests for unique keys, relationships, non-overlapping rider intervals.
Verify: dbt build --project-dir dbt --select staging core passes; R5 test: intervals split at hour
boundaries and no rider exceeds 60 online minutes in any hour.
Don't: join ledger to lines here.


## Step 8: SQL marts
Goal: Report-ready tables without double counting.
Depends on: 7.
Tasks
 1. Aggregate ledger to one row per request before joining to fact_request.
 2. mart_request: one row per submission; revenue and cost components; costs shown as positive expenses
    after reversals.
 3. mart_ledger_daily by posting date for accounting reconciliation.
 4. mart_zone_hour: complete zone × hour calendar; bookings by service; rider time allocated by actual
    overlap. True zero demand = 0; missing feed = unknown (NULL + flag).
 5. Keep pooled rider supply at zone-hour grain only, never repeated per service.
 6. Item lines, stockouts and review holds in separate marts. Pharmacy review detail in a restricted table.
Verify: dbt build --select mart; tests: request count equals submissions; ledger total equals mart total;
adding a basket line changes neither request count nor contribution.


## Step 9: KPIs, cohorts and reconciliation
Goal: Numbers proven correct in SQL before Power BI.
Depends on: 8.
Tasks
 1. KPI SQL views following kpis.md.
 2. ROW_NUMBER to sequence completed jobs, LEAD to find the next one.
 3. Customer cohort table and weekly recency/frequency/contribution snapshot. Apply 30-day eligibility
    first.
 4. Baseline view: first four complete operating weeks; matched-zone comparison with request counts.
Verify: pytest tests/golden/. The worked example must give exactly: on time 87.5%, cancellation 20%,
net revenue 85, contribution 17, margin 20%, contribution per submission 1.70.
Don't: claim business impact (such as the 10% cancellation goal) from synthetic data.


## Step 10: Power BI semantic model
Goal: A model that matches SQL.





Depends on: 9.
The agent writes text; the human works in Power BI Desktop (Windows).
Tasks
1. powerbi/model.md: tables, relationships (one-to-many, single direction), separate cohort date and
    forecast target date.
2. powerbi/measures.dax: explicit measures using DIVIDE; for example Requests = COUNTROWS(mart_request),
    Margin % = DIVIDE([Contribution], [Net Revenue]).
3. Parameterised connection to the mart schema; row-level security design by city.
4. SQL comparison queries for each service and two date ranges.
5. [HUMAN] import the marts, apply relationships and measures, save the PBIX.
Verify: [HUMAN] cards, drill-through rows and grand totals equal the SQL results.
Don't: hand-generate a .pbix file; don't average percentages.


## Step 11: Four report pages and access control (PRD page 3)
Goal: Pages that answer the five users' decisions.
Depends on: 10.
The agent writes powerbi/pages.md (visual, fields, measure, filter, drill-through for each); the human builds.
1. Business performance: net revenue, contribution, margin trends; service → cost waterfall → requests.
2. Operations: pending, cancellations, on-time, rider earnings, stockouts, review holds; drill to delayed
    jobs by stage.
3. Customers: cohort retention, repeat, service overlap, churn bands (placeholder until Step 13); suppress
    small groups (D5).
4. Geographic demand: pickup-zone map, hour × weekday heatmap, forecast vs scheduled riders
    (placeholder until Step 13).
All pages: synced date/city/zone/service filters where they apply, open count, data cutoff, last successful
refresh, blank for undefined ratios, shared rider capacity labelled.
Verify: [HUMAN] restricted viewer sees only their city, exports respect this, pharmacy detail is hidden from
unauthorised users, small groups stay suppressed under drill-down.


## Step 12: ETA and demand models (PRD page 6)
Goal: Models that must beat simple baselines.
Depends on: 9.
Tasks
1. Features only from information available at prediction time.
2. Time split: train earlier, tune later, test on the latest fully labelled period. No random split.
3. ETA (minutes to completion): gradient boosting vs service-zone historical median; MAE and 90th
    percentile absolute error.
4. Demand (next 24 h by zone and service): lags and calendar vs same hour last week; total absolute error
    / total actual; peak-hour bias.
5. Write scores to ml with model version, cutoff, target time. Write docs/model_evaluation.md.
Verify: pytest tests/unit/test_features.py includes a leakage test (changing future data does not change
features); report shows baseline vs model.
Don't: promote a model that does not beat its baseline. Synthetic-data scores only prove the pipeline works.


## Step 13: Riders needed, customer risk, price simulation
Goal: Decision support for human review.
Depends on: 11, 12.
Tasks





1. Riders = ceil(Σ(forecast jobs × busy minutes) / (60 × target utilization)). Test: 24 jobs × 20 min at 80%
   = 10. Check eligibility; subtract scheduled capacity.
2. Risk: customers active in past 60 days; target = no completion in next 30 days. Logistic regression vs
   recency ranking; precision in top 10% and calibration. Leave the full 30-day window before each split.
3. Pricing (simulation only): base fee + rate × km; +10% for eligible rides when forecast workload exceeds
   capacity; apply cap (D6). Stale inputs or zero supply → base price and flag. Never pharmacy. Log rule
   version; compare contribution under several cancellation assumptions.
4. Feed results into pages 3 and 4.
Verify: pytest tests/unit/test_riders.py tests/unit/test_pricing.py tests/unit/test_risk_labels.py.
Don't: auto-move riders or apply any price.


## Step 14: Orchestration, monitoring, release
Goal: Reliable hourly operation and handover.
Depends on: 13.
Tasks
1. run_pipeline.py: ingest → validate → dbt build/test → score → publish. Use a lock so runs never overlap.
2. Build into a candidate schema; publish to mart in one transaction only if all tests pass. Otherwise keep
   the last validated snapshot.
3. Schedule hourly (cron or Task Scheduler). Alert on failed loads and stale data.
4. Power BI refresh: hourly needs suitable capacity (Pro allows 8 scheduled refreshes a day; Premium/PPU
   allows up to 48). Resolve D11.
5. docs/runbook.md: failure, replay, rollback, backup/restore.
6. Clean-machine run; access tests; sign-off.
Verify: a deliberately broken batch leaves published data unchanged and raises an alert; [HUMAN] operations
and finance sign off R1–R6, reconciliation and access tests.
Don't: connect real data without local privacy, retention and pharmacy compliance approval.
