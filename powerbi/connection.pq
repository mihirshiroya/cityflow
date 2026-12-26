(TableName as text) as table =>
let
    Source = PostgreSQL.Database(Server, Database),
    Rows = Source{[Schema="mart", Item=TableName]}[Data],
    Tagged = if Table.HasColumns(Rows,"city") then Rows else Table.AddColumn(Rows,"city", each "pilot", type text)
in
    Tagged
