# CityFlow progress
Rules: [ ] pending, [x] done and verified. Tick a box only after its check has passed.
Tick Step complete only when every box above it is ticked. [HUMAN] boxes are ticked by the human only.
If blocked, leave the box empty and write the reason under Notes.


## Step 1: Project scaffold
- [x] Repo layout, git, .gitignore
- [x] PostgreSQL runs via Docker Compose
- [x] Pinned dependencies and config loader
- [x] dbt connects with exact schema names
- [x] README setup steps
- [x] Step 1 complete
Evidence (2026-12-26, 6757e1e) — Clean copy with new volume, uv sync --locked, docker compose up -d --wait, 5 pytest passes, dbt debug connected, check_schemas passed.
Notes:


## Step 2: Contracts and business rules
- [x] Event contract and JSON Schema
- [x] State machines for four services
- [x] KPI dictionary with null and date rules
- [x] Ledger sign convention
- [ ] [HUMAN] Contracts and DECISIONS.md approved
- [ ] Step 2 complete
Evidence (2026-12-26, 81aaa08) — 19 pytest passes including schema validation. Reviewed R1–R6 and metric coverage against PRD pages 2–3.
Notes: The user authorized proceeding through Step 14 with defaults. Formal review and Power BI capacity remain open for release.


## Step 3: Database schemas and raw layer
- [x] Six schemas created
- [x] Append-only raw tables
- [x] ops checkpoint, exception and run tables
- [x] Init is re-runnable
- [x] Step 3 complete
Evidence (2026-12-26, c79a8c9) — pytest passed. Initialized twice and rejected UPDATE, DELETE and TRUNCATE.
Notes:


## Step 4: Synthetic data and golden fixtures
- [x] Seeded six-month, five-zone generator
- [x] Golden edge-case fixtures
- [x] Worked example fixture
- [x] Concurrent stock test passes
- [x] Pharmacy approval block tested
- [x] Step 4 complete
Evidence (2026-12-26, 281786f) — pytest passed. Full seed replay identical. Two competing reservations produced one winner. Unapproved dispatch rejected.
Notes:


## Step 5: Ingestion, deduplication, replay
- [x] Immutable batch loading
- [x] Replay window and deduplication




- [x] Exception handling
- [x] Checkpoint only advances on success
- [x] Step 5 complete
Evidence (2026-12-26, 521a801) — pytest passed. Replay, conflicting IDs, invalid envelopes and forced rollback passed.
Notes:


## Step 6: State rebuild and validation
- [x] State machine with unit tests
- [x] Event-order rebuild
- [x] R1 test passes
- [x] R2 test passes
- [x] R3 test passes
- [x] R4 test passes
- [x] R6 test passes
- [x] Step 6 complete
Evidence (2026-12-26, ad99165) — pytest passed. R1–R4, R6 and impossible transition checks passed.
Notes:


## Step 7: Core warehouse
- [x] Dimensions
- [x] Facts at the stated grains
- [x] Key, reference and overlap tests
- [x] R5 test passes (60-minute limit)
- [x] Step 7 complete
Evidence (2026-12-26, 305ef11) — pytest passed. dbt build --select staging core passed 15 nodes. Midnight split returned 20 and 30 minutes.
Notes:


## Step 8: SQL marts
- [x] mart_request without fan-out
- [x] mart_ledger_daily
- [x] mart_zone_hour with zero vs unknown
- [x] Operational and restricted marts
- [x] Extra-line invariance test
- [x] Step 8 complete
Evidence (2026-12-26, ba40e58) — pytest passed. 25 dbt nodes passed. 86,880 calendar rows. Second line left totals unchanged.
Notes:


## Step 9: KPIs, cohorts and reconciliation
- [x] KPI views
- [x] Cohort and weekly snapshot
- [x] Baseline and matched-zone view
- [x] Worked example matches exactly
- [x] Step 9 complete
Evidence (2026-12-26, 9279d53) — pytest passed. SQL golden results 87.5%, 20%, 85, 17, 20% and 1.70. Mart build passed.
Notes:


## Step 10: Power BI semantic model
- [x] model.md and measures.dax




- [x] SQL comparison queries
- [ ] [HUMAN] PBIX model built
- [ ] [HUMAN] Totals match SQL
- [ ] Step 10 complete
Evidence (2026-12-26, a800753) — pytest passed. SQL produced four services and total in both windows plus detail. Desktop validation pending.
Notes:


## Step 11: Report pages and access control
- [x] pages.md specification
- [ ] [HUMAN] Business performance page
- [ ] [HUMAN] Operations page
- [ ] [HUMAN] Customers page
- [ ] [HUMAN] Geographic demand page
- [ ] [HUMAN] Access, export and suppression tests
- [ ] Step 11 complete
Evidence (2026-12-26, a74b1ee) — pytest passed. Four page specifications checked against PRD. Desktop and Service tests pending.
Notes:


## Step 12: ETA and demand models
- [x] Leakage-safe features and time splits
- [x] ETA model vs baseline
- [x] Demand model vs baseline
- [x] Scores stored and evaluation report
- [x] Step 12 complete
Evidence (2026-12-26, 8c2901f) — pytest passed. Synthetic backtest stored 640 ETA and 480 demand scores. Future mutation test passed.
Notes:


## Step 13: Riders, customer risk, pricing
- [x] Riders-needed calculation (10-rider test)
- [x] Churn risk model vs recency
- [x] Price simulation with fallbacks
- [ ] [HUMAN] Pages 3 and 4 updated
- [ ] Step 13 complete
Evidence (2026-12-26, 60a2aa1) — pytest passed. Capacity, pricing and label tests passed. Wrote 120 staffing and 360 price scenarios. Desktop changes pending.
Notes:


## Step 14: Orchestration and release
- [x] Single pipeline with lock
- [x] Publish only validated snapshot
- [x] Schedule and alerts
- [x] Runbook and clean-machine run
- [ ] [HUMAN] Power BI refresh configured
- [ ] [HUMAN] Operations and finance sign-off
- [ ] Step 14 complete
Evidence (2026-12-26, step 14) — pytest passed. Fresh checkout, isolated virtual environment and new PostgreSQL volume on this host passed. Final build passed 31 dbt nodes. SQL access checks passed. Injected missing hour triggered an alert and preserved schema, timestamp and contribution. Foreground hourly mode available. See the Compose scheduler verification below.
Notes:

## Release follow-up

- HTTPS alerts for pipeline errors and stale feeds. Mock delivery checks cover success, rejected redirects, server errors and insecure URLs. Operator endpoint verification remains pending.
- Compose hourly profile published run 6 with 31 passing dbt nodes. PostgreSQL and the non-root scheduler use restart policies. A running Docker host is still required.
- Reporting role passed all 12 table checks and reconciled 4,541 detail rows against ten SQL summaries. Power Query and DAX still need Desktop testing.
- Recovery rehearsal passed in a disposable PostgreSQL 16 instance. Verified 6,745 requests, INR 43,835.00 contribution, 480 forecasts and original publication time after rollback.
- Windows report creation, RLS, gateway, refresh, alerts and approval steps are documented in [release.md](release.md). Human approvals remain open.
- Portable Power BI model built from the synthetic reader snapshot. Microsoft Tabular Object Model deserialized 18 tables and 30 relationships. Embedded input totals checked in pytest.
- Moved measures to the refresh table to avoid the Contribution measure and contribution column sharing a name. Added zero-count cards and matrix colour measures.
- Business performance page added with local model link, synced slicers, monthly trends, contribution waterfall and request-level detail. PBIR schemas and bindings checked.
- Operations page added with quality trends, workforce and stock metrics, holds and longest-job detail. Schema, position and binding checks passed.
- Customers page uses suppressed aggregates only, with separate cohort and risk snapshot controls. Verified group sizes and report bindings.
- Geographic demand page includes hourly heatmap, service forecast and shared capacity. Zone bars stand in for unprovided pilot polygons.
- All four PBIR pages packaged for Desktop. Microsoft Power Query parser accepted 18 M partitions. The archive contains the synthetic snapshot only. Desktop rendering, DAX execution and PBIX save remain unverified on Linux.
