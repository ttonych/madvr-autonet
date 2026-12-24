"""Build the portable terminal client from the checkout, never from local settings."""

from importlib import metadata
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
GUIDE = "MADVR_AUTONET_SETTINGS.md"


def build():
    DIST.mkdir(exist_ok=True)
    target = DIST / "madvr_tui.pyz"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as z:
        z.writestr("__main__.py", "from madvr_tui import main\nmain()\n")
        z.write(SRC / "madvr_tui.py", "madvr_tui.py")
        for path in sorted((SRC / "madvr_autonet").glob("*.py")):
            z.write(path, path.relative_to(SRC).as_posix())
        for filename in ("__init__.py", GUIDE):
            z.write(ROOT / "docs" / filename, "madvr_autonet/docs/" + filename)
        for name in ("prompt_toolkit", "wcwidth"):
            dist = metadata.distribution(name)
            for path in dist.files:
                if path.parts[0] == name and path.suffix == ".py":
                    z.write(path.locate(), path.as_posix())
                elif path.parts[0].endswith(".dist-info") and path.name in (
                    "LICENSE",
                    "AUTHORS.rst",
                    "METADATA",
                ):
                    z.write(path.locate(), path.as_posix())
            print(name, dist.version)
    print(target)


if __name__ == "__main__":
    build()
