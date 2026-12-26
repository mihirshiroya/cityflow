from cityflow.db import connect, initialize
from cityflow.ingest import land, process
from cityflow.simulator import generate
from cityflow.validate import validate

if __name__ == "__main__":
    with connect() as db:
        initialize(db)
        land(db, "pilot-v1", "sim", generate())
        process(db, "sim", validate)
        print(db.execute("select count(*) from staging.requests").fetchone())
        print(
            db.execute(
                "select reason,count(*) from ops.exception_queue group by reason"
            ).fetchall()
        )
