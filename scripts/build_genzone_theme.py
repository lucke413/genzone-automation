#!/usr/bin/env python3
"""Package the versioned Popzine theme as a directly installable WordPress ZIP."""
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "wordpress" / "themes" / "popzine"


def main():
    for required in ("style.css", "index.php", "functions.php", "single.php"):
        if not (SOURCE / required).is_file():
            raise SystemExit(f"File tema mancante: {required}")
    style = (SOURCE / "style.css").read_text(encoding="utf-8")
    version = re.search(r"(?m)^Version:\s*(\d+\.\d+\.\d+)\s*$", style)
    if not version:
        raise SystemExit("Versione tema WordPress mancante")
    target = ROOT / "build" / f"genzone-theme-v{version.group(1)}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in SOURCE.rglob("*") if path.is_file())
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in files:
            if any(part.startswith(".") or part == "__pycache__" for part in path.relative_to(SOURCE).parts):
                continue
            archive.write(path, "popzine/" + path.relative_to(SOURCE).as_posix())
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise SystemExit("Archivio tema non valido")
    print(target.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
