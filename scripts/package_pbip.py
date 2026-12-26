"""Package only the known report definitions. Never include Desktop cache or settings."""

from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from cityflow.config import ROOT

base = ROOT / "powerbi/project"
dest = base.parent / "CityFlow-PBIP.zip"
patterns = [
    "CityFlow.pbip",
    "CityFlow.SemanticModel/model.bim",
    "CityFlow.SemanticModel/definition.pbism",
    "CityFlow.Report/definition.pbir",
    "CityFlow.Report/definition/**/*.json",
    "CityFlow.Report/StaticResources/RegisteredResources/CityFlow.json",
]


def package():
    with ZipFile(dest, "w") as archive:
        for pattern in patterns:
            for path in sorted(base.glob(pattern)):
                name = path.relative_to(base).as_posix()
                if path.is_symlink() or "/.pbi/" in name:
                    raise ValueError(name)
                info = ZipInfo(name)
                info.external_attr = 0o100644 << 16
                archive.writestr(
                    info,
                    path.read_bytes().replace(b"\r\n", b"\n"),
                    compress_type=ZIP_DEFLATED,
                    compresslevel=9,
                )


if __name__ == "__main__":
    package()
