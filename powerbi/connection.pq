(TableName as text) as table =>
let
    Allowed = {"public_requests","workforce","mart_stockouts","mart_holds",
               "customer_groups","risk_groups","mart_zone_hour","mart_supply",
               "demand","staffing","baseline","refresh"},
    Source = PostgreSQL.Database(Server, Database),
    Rows = if List.Contains(Allowed, TableName)
           then Source{[Schema="mart", Item=TableName]}[Data]
           else error "Use a CityFlow reporting table",
    Tagged = if Table.HasColumns(Rows,"city") then Rows else Table.AddColumn(Rows,"city", each "pilot", type text),
    Pilot = Table.SelectRows(Tagged, each [city] = "pilot" and [is_synthetic] = true),
    TimeField = Record.FieldOrDefault([mart_zone_hour="h",mart_supply="h",mart_stockouts="observed",staffing="target",demand="target"],TableName,null),
    Timed = if TimeField = null then Pilot else Table.AddColumn(Pilot,"LocalTime",
        each DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(Record.Field(_,TimeField),5,30)),type datetime),
    Dated = if TimeField = null then Timed else Table.AddColumn(Timed,"LocalDate", each Date.From([LocalTime]),type date),
    Zoned = if TableName = "mart_stockouts" then Table.RenameColumns(Dated,{{"store","zone"}}) else Dated
in
    Zoned
