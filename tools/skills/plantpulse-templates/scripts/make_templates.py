#!/usr/bin/env python3
"""Write PlantPulse import files from prepared rows, after the checks that need no plant data.

    python3 make_templates.py rows.json OUT_DIR

rows.json: {"assets": [{"code": "PM1", "name": "Paper machine 1", ...}, ...], "pm_plans": [...], ...}
Keys are the template kinds and the column names of reference/templates.json (for cutting_orders, the English
headers such as "Width (mm)"). Writes OUT_DIR/<kind>_import_template.xlsx for every kind, in import order, and
prints the problems found. Exit code 1 if any file has an error: fix the rows and run again.

The app checks much more (codes that must exist in the plant, allowed values, hierarchy); always Preview in the
app and fix what errors.csv lists."""

import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE.parent / "reference" / "templates.json").read_text(encoding="utf-8"))
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?$")


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def check(kind: str, rows: list[dict]) -> list[str]:
    spec = SPEC["kinds"][kind]
    cols = {c["name"]: c["meaning"] for c in spec["columns"]}
    out: list[str] = []
    unknown = sorted({k for r in rows for k in r} - set(cols))
    if unknown:
        out.append(f"unknown columns (not read by the app): {', '.join(unknown)}")
    seen: dict[str, int] = {}
    for i, r in enumerate(rows, start=2):
        for req in spec["required"]:
            if _blank(r.get(req)):
                out.append(f"row {i}: {req} is required")
        key = spec.get("unique")
        if key and not _blank(r.get(key)):
            k = str(r[key]).strip().upper()
            if k in seen:
                out.append(f"row {i}: duplicate {key} {r[key]} (also row {seen[k]})")
            seen.setdefault(k, i)
        for c, v in r.items():
            if _blank(v) or c not in cols or isinstance(v, (date, datetime)):
                continue
            m = cols[c]
            if m.startswith("YYYY-MM-DD HH:MM") and not DATETIME.match(str(v).strip()):
                out.append(f"row {i}: {c} must be YYYY-MM-DD HH:MM, got {v!r}")
            elif m.startswith("YYYY-MM-DD") and not m.startswith("YYYY-MM-DD HH") and not DATE.match(str(v).strip()):
                out.append(f"row {i}: {c} must be YYYY-MM-DD, got {v!r}")
            elif m.split(" ")[0] in {"number", "integer"} or m.startswith("Hours > 0"):
                try:
                    float(str(v).replace(",", ""))
                except ValueError:
                    out.append(f"row {i}: {c} must be a number, got {v!r}")
    return out


def write(kind: str, rows: list[dict], path: Path) -> None:
    spec = SPEC["kinds"][kind]
    names = [c["name"] for c in spec["columns"]]
    wb = Workbook()
    ws = wb.active
    ws.title = spec["sheet"]
    ws.append(names)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="92D050")
    for r in rows:
        ws.append([None if _blank(r.get(n)) else r.get(n) for n in names])
    ws.freeze_panes = "A2"
    for i, n in enumerate(names, start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = max(12, min(40, len(n) + 4))
    help_ws = wb.create_sheet("instructions")
    help_ws.append(["column", "meaning"])
    for c in spec["columns"]:
        help_ws.append([c["name"], c["meaning"]])
    help_ws.append([])
    help_ws.append([f"Import at: {spec['where_in_app']}. Preview first; nothing is saved while any row has an error."])
    wb.save(path)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out_dir = Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    bad = [k for k in data if k not in SPEC["kinds"]]
    if bad:
        raise SystemExit(f"unknown kinds: {', '.join(bad)} (use: {', '.join(SPEC['order'])})")
    failed = False
    for n, kind in enumerate([k for k in SPEC["order"] if k in data], start=1):
        rows = data[kind]
        problems = check(kind, rows)
        path = out_dir / SPEC["kinds"][kind]["file"]
        write(kind, rows, path)
        status = "OK" if not problems else f"{len(problems)} problem(s)"
        print(f"{n}. {path.name}: {len(rows)} rows, {status}")
        for p in problems[:50]:
            print(f"   - {p}")
        if len(problems) > 50:
            print(f"   ... and {len(problems) - 50} more")
        failed |= bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
