# Synthetic pilot operations

Use a dedicated database. Reserve raw, ops, staging, core, ml, candidate,
mart and cityflow_previous for this application. Only mart is a reporting
interface. Do not add unrelated objects or connect operational records.

## Start and monitor

Follow the README from the root. Run the pipeline once before enabling
the hourly job. Use one supervisor with the activated virtual environment
and the repository as working directory. The built-in scheduler runs at
startup and at the next UTC hour after each run. For cron instead, install
the following line in the service account's crontab after adjusting paths.

```
0 * * * * cd /workspace/cityflow && .venv/bin/python -m cityflow.run_pipeline
```

Route standard error and nonzero exits to the operator. Review
ops.pipeline_run, ops.exception_queue and mart.refresh after every failure.
A session advisory lock prevents overlap. Investigate unfinished runs
against pg_stat_activity before restarting. Raw arrivals commit independently.
Only a validated rebuild advances the checkpoint. dbt rebuilds staging and
core outside publication. Candidate tests, score generation and size checks
must succeed before the schema switch. A failed switch rolls back.

This six-month fixture is historical. Freshness alerts are intentional.
Jobs replay the same immutable pilot-v1 input, without manufacturing current
events. Booking time is the prediction time for the historical ETA backtest.
Forecast targets follow the final full fixture day. Supply repeats the last
day's roster. Every service assumes 20 busy minutes. Bike scenarios assume
INR 10 plus INR 2 per km over 5 km, INR 12 fulfilled cost, INR 1 cancellation
cost and 0%, 10% or 20% cancellation. Stale or absent supply forces base price.
No price, dispatch or customer action is sent externally.

## Failure and replay

Inspect the failed dbt node and exception reason. Correct the source using
a new event ID and batch ID. Never edit raw rows. Retry the same pipeline
command after repairing configuration. For approved historical backfills
pause scheduling, back up first and lower the affected ops.checkpoint watermark
to the earliest source update in scope. Existing event IDs stay deduplicated.
Rebuilding already validated state after changing business logic requires
a separate clean pilot database and reconciliation before switching reports.
Register known missing zone/service hours in ops.feed_gap. Scoring stops on
unknown demand. The historical pilot assumes complete coverage otherwise.

## Recovery

Keep encrypted backups outside the repository. Pause jobs and run from Bash.

```sh
docker compose exec -T postgres pg_dump -Fc -U cityflow cityflow > cityflow.dump
docker compose exec -T postgres createdb -U cityflow cityflow_restore
docker compose exec -T postgres pg_restore --exit-on-error --no-owner --no-acl -U cityflow -d cityflow_restore < cityflow.dump
```

Verify restored request counts, posting totals, score counts and cutoff in
the isolated database. Restore role grants explicitly before connecting BI.
For a one-run rollback verify cityflow_previous.refresh exists and is approved,
pause imports and jobs and run the transaction below as owner. Preserve the
rejected snapshot for investigation. Resume only after reconciliation.

```sql
begin;
select pg_advisory_xact_lock(763342);
revoke usage on schema mart from cityflow_report;
alter schema mart rename to rejected_snapshot;
alter schema cityflow_previous rename to mart;
grant usage on schema mart to cityflow_report;
commit;
```

## Release gates

Run sql/check_access.sql with psql and ON_ERROR_STOP enabled. Grant the
cityflow_report group only to an approved read-only login. Test every Power BI
viewer and export path separately. Confirm gateway connectivity and hourly
capacity before scheduling imports after publication. Pro's eight daily
scheduled refreshes cannot cover hourly updates. Confirm a suitable PPU or
Premium capacity with the tenant owner. Obtain operations and finance review
of R1–R6, reconciliation and access tests. Real records require privacy,
retention and pharmacy compliance approvals.

## Isolated recovery rehearsal

After two successful publications with the current pipeline, run
`bash scripts/rehearse_restore.sh` between scheduled jobs from the project
root. The script streams a custom-format dump to a disposable, network-isolated
PostgreSQL 16 server. It checks request count, contribution, forecast count
and publication time, switches to the earlier schema in a transaction, then
rolls back and checks the original metrics again. If a publication overlaps
the dump, rerun during an idle period. The source is read-only during this
exercise. The disposable server does not retain a backup or test login grants.

For [release setup](release.md), prefer the Compose hourly profile on an
always-on Docker host. Do not also install cron. Monitor
`docker compose logs --tail 40 scheduler` and compare the last finished
publication against wall-clock time independently from the fixture cutoff.
