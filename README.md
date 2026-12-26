# CityFlow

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

The check runs pytest, dbt debug and the schema naming macro. Until warehouse
models exist dbt warns about unused model paths. For manual dbt commands set
DBT_PROFILES_DIR to dbt and export POSTGRES_PASSWORD from your local .env.
Use synthetic data only. Do not commit secrets, datasets or trained models.
