import json, sys, pathlib
from referencing import Registry, Resource
from jsonschema import Draft7Validator

root = pathlib.Path(sys.argv[1]) / "fabric"
if not root.is_dir():
    raise SystemExit("Pass the Microsoft json-schemas checkout root")
registry = Registry()
for f in root.rglob("schema*.json"):
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
        if "$id" in d and "$schema" in d:
            registry = registry.with_resource(
                d["$id"], Resource.from_contents(d)
            ).with_resource(
                "https://developer.microsoft.com/json-schemas/fabric/"
                + f.relative_to(root).as_posix(),
                Resource.from_contents(d),
            )
    except ValueError:
        continue
count = 0
for f in pathlib.Path("powerbi/project").rglob("*"):
    if not f.is_file() or f.suffix == ".bim" or "StaticResources" in f.parts:
        continue
    d = json.loads(f.read_text())
    if "$schema" not in d:
        continue
    schema = registry.contents(d["$schema"])
    for e in Draft7Validator(schema, registry=registry).iter_errors(d):
        print(f, e.json_path, e.message[:200])
        sys.exit(1)
    count += 1
print("Validated", count, "PBIP / PBIR documents")
