"""Generate editable, native PBIR visuals. Coordinates use a 1440 x 900 canvas."""

import json
from hashlib import sha256
from cityflow.config import ROOT

BASE = ROOT / "powerbi/project"
REPORT = BASE / "CityFlow.Report"
DEF = REPORT / "definition"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
PREFIX = "item/report/definition/"
NAVY = "#112D45"
TEAL = "#087F78"
INK = "#18354A"
WHITE = "#FFFFFF"


def write(path, data, schema=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if schema:
        data = {"$schema": SCHEMA + schema + "/schema.json", **data}
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def uid(text):
    return sha256(text.encode()).hexdigest()[:20]


def shell():
    write(
        BASE / "CityFlow.pbip",
        dict(
            version="1.0",
            artifacts=[dict(report=dict(path=REPORT.name))],
            settings=dict(enableAutoRecovery=True),
        ),
        "pbip/pbipProperties/1.0.0",
    )
    write(
        REPORT / "definition.pbir",
        dict(
            version="4.0",
            datasetReference=dict(byPath=dict(path="../CityFlow.SemanticModel")),
        ),
        "item/report/definitionProperties/2.0.0",
    )
    write(DEF / "version.json", dict(version="2.0.0"), PREFIX + "versionMetadata/1.0.0")
    theme = dict(
        name="CityFlow Harbour",
        dataColors=[TEAL, "#3763B0", "#E48C37", "#895CA8", "#50B7B5", "#BA4C57"],
        background=WHITE,
        foreground=INK,
        tableAccent=TEAL,
        good=TEAL,
        neutral="#D58A24",
        bad="#BC4949",
    )
    write(REPORT / "StaticResources/RegisteredResources/CityFlow.json", theme)
    packages = []
    themes = {}
    for key, name, kind, path in [
        ("baseTheme", "CY24SU10", "SharedResources", "BaseThemes/CY24SU10.json"),
        ("customTheme", "CityFlow.json", "RegisteredResources", "CityFlow.json"),
    ]:
        themes[key] = dict(name=name, reportVersionAtImport="5.55", type=kind)
        packages.append(
            dict(
                name=kind,
                type=kind,
                items=[dict(name=name, path=path, type=key[0].upper() + key[1:])],
            )
        )
    write(
        DEF / "report.json",
        dict(
            themeCollection=themes,
            resourcePackages=packages,
            settings=dict(exportDataMode="None", useStylableVisualContainerHeader=True),
        ),
        PREFIX + "report/2.1.0",
    )


def literal(value):
    if type(value) == bool:
        text = str(value).lower()
    elif isinstance(value, int):
        text = str(value) + "D"
    else:
        text = "'" + value.replace("'", "''") + "'"
    return dict(expr=dict(Literal=dict(Value=text)))


def color(hexcode):
    return dict(solid=dict(color=literal(hexcode)))


def style(**props):
    return [dict(properties=props)]


def field(key):
    entity, prop = key.split(".", 1) if "." in key else ("refresh", key)
    return {
        "Column" if "." in key else "Measure": dict(
            Expression=dict(SourceRef=dict(Entity=entity)), Property=prop
        )
    }


def projection(key):
    label = key.split(".")[-1].replace("_", " ").title() if "." in key else key
    return dict(
        field=field(key),
        queryRef=key if "." in key else "refresh." + key,
        nativeQueryRef=label,
        displayName=label,
    )


class Page:
    def __init__(self, n, title, filters, metrics):
        self.name = uid("CityFlow" + str(n))
        self.folder = DEF / "pages" / self.name
        self.count = 0
        write(
            self.folder / "page.json",
            dict(
                name=self.name,
                displayName=title,
                width=1440,
                height=900,
                displayOption="FitToPage",
                objects=dict(
                    background=style(color=color("#EDF3F6"), transparency=literal(0))
                ),
            ),
            PREFIX + "page/1.4.0",
        )
        self.text(
            (0, 0, 1440, 70),
            f"   CITYFLOW     /     0{n}      •      {title}",
            NAVY,
            WHITE,
            22,
        )
        self.card((24, 842, 1392, 44), "Snapshot", "", NAVY, WHITE, 12)
        width = (1392 - 12 * (len(filters) - 1)) // len(filters)
        for i, (label, key) in enumerate(filters):
            self.add(
                (24 + i * (width + 12), 82, width, 82),
                "slicer",
                label,
                dict(Values=[key]),
                objects=dict(
                    data=style(mode=literal("Dropdown")),
                    header=style(show=literal(False)),
                ),
                syncGroup=dict(
                    groupName=key.replace(".", "_"),
                    fieldChanges=True,
                    filterChanges=True,
                ),
            )
        for i, (label, key) in enumerate(metrics):
            self.card(
                (24 + i * (1404 // len(metrics)), 176, 1404 // len(metrics) - 12, 104),
                key,
                label,
                TEAL if i == 0 else WHITE,
                WHITE if i == 0 else INK,
                23,
            )

    def add(
        self,
        box,
        kind,
        title,
        roles=None,
        bg=WHITE,
        fg=INK,
        sort=None,
        descending=False,
        **attributes,
    ):
        x, y, w, h = box
        self.count += 1
        name = uid(self.name + "-" + str(self.count))
        container = dict(
            background=style(
                show=literal(True), color=color(bg), transparency=literal(0)
            )
        )
        if title:
            container["title"] = style(
                show=literal(True),
                text=literal(title),
                fontColor=color(fg),
                fontSize=literal(12),
                bold=literal(True),
                alignment=literal("left"),
            )
        spec = dict(visualType=kind, visualContainerObjects=container, **attributes)
        if roles:
            spec["query"] = dict(
                queryState={
                    role: dict(projections=[projection(k) for k in keys])
                    for role, keys in roles.items()
                }
            )
            if sort:
                spec["query"]["sortDefinition"] = dict(
                    sort=[
                        dict(
                            field=field(sort),
                            direction="Descending" if descending else "Ascending",
                        )
                    ]
                )
        data = dict(
            name=name,
            position=dict(
                x=x,
                y=y,
                width=w,
                height=h,
                z=self.count * 1000,
                tabOrder=self.count * 1000,
            ),
            visual=spec,
        )
        write(
            self.folder / "visuals" / name / "visual.json",
            data,
            PREFIX + "visualContainer/2.1.0",
        )

    def text(self, box, text, bg, fg, size):
        run = dict(
            value=text,
            textStyle=dict(
                fontFamily="Segoe UI Semibold", fontSize=f"{size}pt", color=fg
            ),
        )
        self.add(
            box,
            "textbox",
            "",
            bg=bg,
            objects=dict(general=style(paragraphs=[dict(textRuns=[run])])),
        )

    def card(self, box, key, title, bg, fg, size):
        self.add(
            box,
            "card",
            title,
            dict(Data=[key]),
            bg,
            fg,
            objects=dict(
                labels=style(
                    color=color(fg),
                    fontSize=literal(size),
                    labelDisplayUnits=literal(1),
                ),
                categoryLabels=style(show=literal(False)),
            ),
        )

    def plot(self, box, title, axis, *measures, kind="lineChart"):
        self.add(box, kind, title, dict(Category=[axis], Y=list(measures)), sort=axis)

    def grid(self, box, title, *keys):
        self.add(box, "tableEx", title, dict(Values=list(keys)))

    def matrix(self, box, title, row, col, value, shade):
        conditional = dict(
            selector=dict(metadata="refresh." + value),
            properties=dict(backColor=dict(solid=dict(color=dict(expr=field(shade))))),
        )
        self.add(
            box,
            "pivotTable",
            title,
            dict(Rows=[row], Columns=[col], Values=[value]),
            objects=dict(
                values=[conditional],
                subTotals=style(
                    rowSubtotals=literal(False), columnSubtotals=literal(False)
                ),
            ),
        )


COMMON = [
    ("Booking month", "BookingDate.Month"),
    ("Pickup zone", "Zone.zone"),
    ("Service", "Service.service"),
    ("City", "City.city"),
]
TOP = (24, 292, 690, 260)
RIGHT = (726, 292, 690, 260)
BOTTOM = (24, 564, 690, 266)
END = (726, 564, 690, 266)
WIDE = (24, 564, 1392, 266)


def business():
    p = Page(
        1,
        "Business performance",
        COMMON,
        [
            ("Net revenue", "Net Revenue"),
            ("Contribution", "Contribution"),
            ("Margin", "Margin %"),
            ("Requests", "Requests"),
            ("Per request", "Contribution per Request"),
            ("Baseline • 4 weeks", "Baseline jobs"),
        ],
    )
    p.plot(
        TOP,
        "01    Revenue and contribution   /   INR",
        "BookingDate.Month",
        "Net Revenue",
        "Contribution",
    )
    p.plot(
        RIGHT,
        "02    Revenue to contribution   /   INR",
        "Bridge.Step",
        "Cost change",
        kind="waterfallChart",
    )
    p.plot(
        (24, 564, 438, 266), "03    Margin by month", "BookingDate.Month", "Margin %"
    )
    p.grid(
        (474, 564, 942, 266),
        "04    Request ledger   /   select a service above",
        "mart_request.service",
        "mart_request.request_id",
        "mart_request.status",
        "Net Revenue",
        "Payouts INR",
        "Processing INR",
        "Contribution",
    )
    return p


def operations():
    p = Page(
        2,
        "Operations",
        COMMON,
        [
            ("On time", "On Time %"),
            ("Cancellation rate", "Cancellation %"),
            ("Open requests", "Open requests"),
            ("Failed jobs", "Exceptions"),
            ("Stockout snapshots", "Stockout Snapshots"),
            ("Review holds", "Held reviews"),
        ],
    )
    p.plot(
        TOP,
        "01    Service quality   /   by booking month",
        "BookingDate.Month",
        "On Time %",
        "Cancellation %",
    )
    p.grid(
        RIGHT,
        "02    Rider capacity   /   shared across services",
        "Zone.zone",
        "Utilization",
        "Hourly Earnings",
        "Stockout Snapshots",
        "Held reviews",
    )
    p.add(
        WIDE,
        "tableEx",
        "03    Longest jobs   /   elapsed minutes and latest stage",
        dict(
            Values=[
                "mart_request.request_id",
                "mart_request.service",
                "mart_request.zone",
                "mart_request.status",
                "mart_request.elapsed_minutes",
                "mart_request.promise",
                "mart_request.eta",
                "mart_request.finished",
            ]
        ),
        sort="mart_request.elapsed_minutes",
        descending=True,
    )
    return p


def customers():
    p = Page(
        3,
        "Customers",
        [
            ("Acquisition cohort", "CohortDate.cohort_month"),
            ("Risk snapshot   /   UTC", "risk_groups.cutoff"),
            ("City", "City.city"),
        ],
        [
            ("Repeat within 30 days", "Repeat 30d"),
            ("Eligible customers", "Eligible Customers"),
            ("Scored customers", "Risk Customers"),
            ("Highest risk decile", "High risk"),
        ],
    )
    p.plot(
        (24, 292, 436, 260),
        "01    Repeat rate by cohort",
        "CohortDate.cohort_month",
        "Repeat 30d",
        kind="clusteredColumnChart",
    )
    p.plot(
        (472, 292, 514, 260),
        "02    Service combinations",
        "customer_groups.services",
        "Overlap Customers",
        kind="clusteredBarChart",
    )
    p.plot(
        (998, 292, 418, 260),
        "03    Citywide risk bands",
        "risk_groups.band",
        "Risk Customers",
        kind="donutChart",
    )
    p.matrix(
        WIDE,
        "04    Weekly retention   /   weeks since first completion   •   small groups suppressed",
        "CohortDate.cohort_month",
        "customer_groups.elapsed_week",
        "Retention %",
        "Retention shading",
    )
    return p


def geographic():
    p = Page(
        4,
        "Geographic demand",
        COMMON,
        [
            ("Observed jobs", "Observed Jobs"),
            ("Next 24 hours   /   jobs", "Forecast Jobs"),
            ("Peak riders   /   shared", "Peak riders"),
            ("Peak gap   /   shared", "Peak gap"),
        ],
    )
    p.plot(
        (24, 292, 420, 260),
        "01    Orders by pickup zone",
        "Zone.zone",
        "Observed Jobs",
        kind="clusteredBarChart",
    )
    p.matrix(
        (456, 292, 960, 260),
        "02    Local demand   /   weekday × hour   •   IST",
        "mart_zone_hour.weekday",
        "mart_zone_hour.hour",
        "Observed Jobs",
        "Job shading",
    )
    p.plot(
        BOTTOM,
        "03    Forecast jobs   /   next 24 hours IST",
        "TargetTime.Hour",
        "Forecast Jobs",
        kind="clusteredColumnChart",
    )
    p.plot(
        END,
        "04    Shared riders   /   all services   •   IST",
        "TargetTime.Hour",
        "Riders Needed",
        "Scheduled Riders",
        "Rider Gap",
    )
    return p


PAGES = [business, operations, customers, geographic]


def generate():
    shell()
    order = [fn().name for fn in PAGES]
    write(
        DEF / "pages/pages.json",
        dict(pageOrder=order, activePageName=order[0]),
        PREFIX + "pagesMetadata/1.0.0",
    )


if __name__ == "__main__":
    generate()
