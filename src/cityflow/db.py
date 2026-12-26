import os

import psycopg
from dotenv import load_dotenv

from cityflow.config import ROOT


def connect():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("CITYFLOW_HOST", "127.0.0.1"),
        dbname="cityflow",
        user="cityflow",
        port=int(os.getenv("CITYFLOW_PORT", "5432")),
        password=os.environ["POSTGRES_PASSWORD"],
        options="-c timezone=UTC",
        connect_timeout=5,
    )


def initialize(db):
    for path in sorted((ROOT / "sql/init").glob("*.sql")):
        db.execute(path.read_text())
