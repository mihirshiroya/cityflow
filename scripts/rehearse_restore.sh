#!/usr/bin/env bash
# Stream the synthetic dump directly into an isolated, disposable server.
set -euo pipefail
metrics="select count(*),sum(contribution),(select count(*) from mart.demand),
  (select extract(epoch from published_at) from mart.refresh)
  from mart.mart_request"
expected=$(docker compose exec -T postgres psql -U cityflow -Atc "$metrics")
docker compose exec -T postgres pg_dump -Fc -U cityflow cityflow |
  docker run --rm -i --network none -e EXPECTED="$expected" -e METRICS="$metrics" --user postgres --entrypoint bash postgres:16 -euc '
    dir=$(mktemp -d)
    initdb -D "$dir" --auth-local=peer --auth-host=reject >/dev/null
    pg_ctl -D "$dir" -o "-k /tmp -c listen_addresses=" -w start >/dev/null
    export PGHOST=/tmp
    createdb restored
    pg_restore --no-owner --no-acl --exit-on-error -d restored
    test "$(psql -d restored -Atc "$METRICS")" = "$EXPECTED"
    psql -d restored -v ON_ERROR_STOP=1 <<SQL
select count(*) requests,sum(contribution) contribution from mart.mart_request;
select cutoff,published_at from mart.refresh;
select count(*) forecast_rows from mart.demand;
begin;
select pg_advisory_xact_lock(763342);
alter schema mart rename to rejected_snapshot;
alter schema cityflow_previous rename to mart;
select count(*) previous_requests from mart.public_requests;
select published_at previous_publication from mart.refresh;
rollback;
select published_at restored_publication from mart.refresh;
SQL
    test "$(psql -d restored -Atc "$METRICS")" = "$EXPECTED"
    pg_ctl -D "$dir" -w stop >/dev/null
  '
