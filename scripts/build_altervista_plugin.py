#!/usr/bin/env python3
"""Build guard: make the GENZONE Altervista distribution a SINGLE WP plugin.

The source modules are standalone MU-plugins and legitimately have WP
Plugin Name headers. They MUST NOT retain these headers when bundled as
submodules inside the downloadable WordPress plugin.
"""
from pathlib import Path
import re
import sys

ROOT = Path("build/altervista-plugin/genzone-altervista-suite")
MAIN = ROOT / "genzone-altervista-suite.php"
MODULES = (
    "genzone-local-interactions.php",
    "genzone-rubriche-v13.php",
    "genzone-pop-experience-v14.php",
    "genzone-media-editor-v15.php",
    "genzone-v16-amazon.php",
    "genzone-v17-magazine-style.php",
    "genzone-v18-polish.php",
    "genzone-v18-legal-setup.php",
    "genzone-v18-8-legal-finalize.php",
    "genzone-v18-3-amazon-engine.php",
)
HEADER = re.compile(r"(?m)^[ \t]*\*[ \t]*Plugin Name:[ \t]*[^\r\n]*(?:\r?\n|$)")

def main():
    if not MAIN.is_file():
        raise SystemExit(f"Plugin principale assente: {MAIN}")
    if not (ROOT / "genzone-retired-community.php").is_file():
        raise SystemExit("Modulo rimozione community assente dal pacchetto")
    for name in MODULES:
        path = ROOT / "modules" / name
        data = path.read_text(encoding="utf-8")
        cleaned, count = HEADER.subn("", data, count=1)
        if count != 1:
            raise SystemExit(f"Modulo senza intestazione sorgente attesa: {path} ({count})")
        path.write_text(cleaned, encoding="utf-8")
    headers = []
    for path in ROOT.rglob("*.php"):
        data = path.read_text(encoding="utf-8")
        if HEADER.search(data[:8192]):
            headers.append(path.relative_to(ROOT).as_posix())
    if headers != ["genzone-altervista-suite.php"]:
        raise SystemExit(f"ERRORE: intestazioni WordPress multiple o assenti: {headers}")
    actual = MAIN.read_text(encoding="utf-8")
    if "Plugin Name: GENZONE Suite Altervista" not in actual[:8192]:
        raise SystemExit("Intestazione principale GENZONE assente")
    print("GENZONE: pacchetto verificato. Un solo Plugin Name in", MAIN)
    print(f"{len(MODULES)} moduli integrati senza intestazioni da plugin indipendenti.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
