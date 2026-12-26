"""Run from the project root with the virtual environment active."""

import os
import subprocess

from dotenv import load_dotenv

load_dotenv(".env")
os.environ["DBT_PROFILES_DIR"] = "dbt"
os.environ["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
subprocess.run(["pytest", "-q"], check=True)
for args in (["debug"], ["run-operation", "check_schemas"]):
    subprocess.run(["dbt", *args, "--project-dir", "dbt"], check=True)
