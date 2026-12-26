FROM python:3.12-slim
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir uv==0.13.9
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt uv sync --native-tls --frozen --no-install-project --no-cache
COPY . .
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt uv sync --native-tls --locked --no-cache && useradd -m worker && chown -R worker dbt
RUN chmod -R a+rX src sql docs config
USER worker
CMD ["/app/.venv/bin/python", "-m", "cityflow.run_pipeline", "--hourly"]
