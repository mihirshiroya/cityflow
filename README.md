# CityFlow

[Open the four-page Power BI project](powerbi/OPEN.md) · [Download the portable ZIP](https://github.com/mihirshiroya/cityflow/raw/refs/heads/main/powerbi/CityFlow-PBIP.zip)

[Windows setup, Power BI, alerts and release checklist](docs/release.md)

Offline analytics for bike rides, grocery, pharmacy and courier requests in one pilot city.
See [progress](docs/PROGRESS.md) for verified capabilities and outstanding reviews.

## Local development

Install Git, uv, Python 3.11+ (tested on 3.12) and Docker with Compose v2.
Start Docker and ensure local port 5432 is free. From the checkout root on
Linux or macOS run

```sh
uv sync --locked
source .venv/bin/activate
python scripts/init_env.py
docker compose up -d --wait
python scripts/check.py
```

On Windows PowerShell run

```powershell
uv sync --locked
.\.venv\Scripts\Activate.ps1
python scripts/init_env.py
docker compose up -d --wait
python scripts/check.py
```

The initializer creates a random local password once. Keep the ignored .env
with its database volume. Changing the file alone cannot rotate an existing
PostgreSQL password. Use docker compose stop to pause the database.

The check runs pytest, dbt debug and the schema naming macro. For manual dbt commands set DBT_PROFILES_DIR to dbt and supply POSTGRES_PASSWORD securely.

## Run the offline pilot

After setup, run once from the checkout root with the virtual environment active.

```sh
python -m cityflow.run_pipeline
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U cityflow -f - < sql/check_access.sql
```

The first command seeds January–June 2025, validates events, builds and tests
dbt tables, backtests models and publishes a synthetic snapshot. Expect a stale
feed alert on this historical fixture. Use the pipeline for publication.
Standalone dbt builds write directly to their target and are for isolated
development only. To keep a foreground scheduler running use
`python -m cityflow.run_pipeline --hourly`. Stop with Ctrl+C between runs.

See [operations](docs/runbook.md), [model results](docs/model_evaluation.md)
and the [Power BI model](powerbi/model.md). The Windows report and release
approvals are tracked independently in [progress](docs/PROGRESS.md).

### Restartable hourly service

After creating .env, run `docker compose --profile hourly up -d --build --wait`
on a dedicated Docker host. The scheduler starts immediately and repeats at
UTC hour boundaries. Use `docker compose logs --tail 40 scheduler` and check
ops.pipeline_run for publication. Container readiness alone does not establish
that a run succeeded. Do not run another scheduler in parallel. To pause both
services use `docker compose --profile hourly stop`. The database volume persists.

For an enterprise proxy with a trusted system CA bundle, build on Linux using
`docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t cityflow-scheduler .`
then run `docker compose -p cityflow --profile hourly up -d --no-build --wait`
from a checkout with Compose project name cityflow. Keep the existing project
name on an initialized host to preserve volume selection.
