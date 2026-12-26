"""Produce a synthetic Power BI acceptance sheet using only reporting privileges."""

from cityflow.db import connect
from cityflow.config import ROOT


def measure_query():
    measures = (ROOT / "powerbi/measures.dax").read_text().splitlines()
    definitions = "\n".join(
        "    MEASURE 'mart_request'[" + name + "] = " + expr
        for name, expr in (line.split(" = ", 1) for line in measures)
    )
    return "DEFINE\n" + definitions + """
EVALUATE
SUMMARIZECOLUMNS(
    ROLLUPADDISSUBTOTAL(mart_request[service], "Grand Total"),
    FILTER(ALL(mart_request[booking_date]),
        (mart_request[booking_date] >= DATE(2025,1,1) && mart_request[booking_date] < DATE(2025,2,1))),
    "Jobs", [Requests], "Revenue", [Net Revenue], "Profit", [Contribution],
    "Margin", [Margin %], "Cancellation", [Cancellation %], "Timely rate", [On Time %]
)
"""


def evidence(db):
    db.execute("set local role cityflow_report")
    cursor = db.execute((ROOT / "powerbi/compare.sql").read_text())
    rows = cursor.fetchall()
    if len(rows) != 10 or not cursor.nextset():
        raise ValueError("Expected two ranges and detail")
    details = cursor.fetchall()
    output = [
        "# Power BI acceptance values",
        "",
        "Synthetic data only. Both date ranges include the start and exclude the end. Amounts in INR. Rates are rounded after aggregation.",
        "",
        "| From | Until | Service | Requests | Revenue | Contribution | Margin | Cancelled | On time |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for start, end, service, n, rev, con, *rates in rows:
        selected = [
            r
            for r in details
            if start <= r[0] < end and (service is None or r[1] == service)
        ]
        if (
            len(set(r[2] for r in selected)),
            sum(r[3] for r in selected),
            sum(r[4] for r in selected),
        ) != (n, rev, con):
            raise ValueError("Drill totals differ")
        fields = [
            start,
            end,
            service or "All",
            n,
            f"{rev:.2f}",
            f"{con:.2f}",
            *["blank" if rate is None else f"{rate:.2%}" for rate in rates],
        ]
        output.append("| " + " | ".join(map(str, fields)) + " |")
    output.extend(
        [
            "",
            f"Verified {len(details):,} detail rows against the SQL groups. Compare these rows with Desktop drill-through using powerbi/compare.sql. Desktop validation is pending.",
        ]
    )
    return "\n".join(output) + "\n"


if __name__ == "__main__":
    (ROOT / "powerbi/install.dax").write_text(measure_query())
    with connect() as db:
        print(evidence(db), end="")
