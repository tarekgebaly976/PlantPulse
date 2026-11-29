#!/usr/bin/env python3
"""Builds the generated part of the Claude skill that turns raw plant data into PlantPulse import templates.

    python3 scripts/build_template_skill.py          # write tools/skills/plantpulse-templates/reference/*
    python3 scripts/build_template_skill.py --check  # fail if the files are not up to date with the app
    python3 scripts/build_template_skill.py --zip DIR  # also write DIR/plantpulse-templates.zip (to add in Claude)

Columns, their meanings and the checks the app makes are read from the import code itself (no app imports, no
database), so the skill stays in step with the templates. SKILL.md and scripts/ in the skill folder are written by
hand."""

import ast
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVC = ROOT / "backend" / "app" / "services"
SKILL = ROOT / "tools" / "skills" / "plantpulse-templates"
REF = SKILL / "reference"

# Import order: every kind needs the ones before it (assets before plans, history work orders before their parts).
ORDER = [
    "assets",
    "parts",
    "failure_codes",
    "pm_plans",
    "lube_plans",
    "pdm_plans",
    "shutdown_plan",
    "wo_history",
    "parts_history",
    "work_orders",
    "cutting_orders",
]
TITLES = {
    "assets": "Equipment (asset register and hierarchy)",
    "parts": "Spare parts and opening stock",
    "failure_codes": "Failure modes / causes / remedies",
    "pm_plans": "Preventive maintenance plans",
    "lube_plans": "Lubrication points and routes",
    "pdm_plans": "Condition monitoring (PdM) measurement points",
    "shutdown_plan": "Shutdown work packages",
    "wo_history": "Work order history from the previous system",
    "parts_history": "Spare parts used on history work orders",
    "work_orders": "Open / planned work orders",
    "cutting_orders": "Customer orders for the cutting plan (paper machine)",
}
WHERE = {  # the page that has the Import button
    "assets": "Assets page → Import",
    "parts": "Inventory page → Import (also Admin → Import tab)",
    "failure_codes": "Failure modes (Admin page) → Import",
    "pm_plans": "PM page → Import",
    "lube_plans": "Lubrication page → Import",
    "pdm_plans": "PdM page → Import",
    "shutdown_plan": "Shutdowns page → Import",
    "wo_history": "Admin page → Import tab → work-order history",
    "parts_history": "Admin page → Import tab → spare-parts history",
    "work_orders": "Work orders page → Import (also on the PM page)",
    "cutting_orders": "Cutting plan (winder) page → Import orders (Excel)",
}
NEEDS = {
    "assets": "departments of the plant (department_code); parents may be in the same file or already in the plant",
    "parts": "nothing",
    "failure_codes": "nothing (equipment_type should match the asset equipment types)",
    "pm_plans": "assets",
    "lube_plans": "assets",
    "pdm_plans": "assets",
    "shutdown_plan": "assets (optional), users for owner",
    "wo_history": "assets",
    "parts_history": "wo_history (imported first); parts for part_code",
    "work_orders": "assets, PM/PdM plans for pm_plan_code, users for assign_to",
    "cutting_orders": "the paper machine's grades and converting units (Production settings)",
}
# Which validator functions hold the checks of each kind (None = the whole module except commit functions).
CHECKS = {
    "assets": ("imports.py", ["validate_assets", "_num", "_date"]),
    "parts": ("imports.py", ["validate_parts", "_num"]),
    "failure_codes": ("failure_modes.py", ["check"]),
    "pm_plans": ("pm_import.py", None),
    "lube_plans": ("lube_import.py", None),
    "pdm_plans": ("pdm_import.py", None),
    "shutdown_plan": ("shutdown_import.py", None),
    "wo_history": ("history_import.py", None),
    "parts_history": ("history_import.py", ["validate_parts_history"]),
    "work_orders": ("wo_import.py", None),
}
# Messages that belong to one history kind only.
HISTORY_PARTS_ONLY = {"used_on is required", "description is required when the part code is blank or not in the spare-parts list"}
EXTRA_REQUIRED = {  # required by a lookup or a parse rather than an "is required" message
    "assets": ["department_code", "level"],
    "pm_plans": ["frequency"],
    "lube_plans": ["asset_code", "quantity", "frequency"],
    "pdm_plans": ["asset_code", "frequency"],
    "wo_history": ["asset_code", "type"],
    "parts_history": ["wo_external_ref", "quantity"],
    "shutdown_plan": ["duration_hours"],
    "failure_codes": ["code"],
}
REQUIRED_OVERRIDE = {  # conditional requirements are explained in the column meanings
    "work_orders": [],
    "cutting_orders": ["Cycle", "Width (mm)", "Quantity"],
}
KEYS = {  # column that must be unique in the file
    "assets": "code",
    "parts": "code",
    "failure_codes": "code",
    "wo_history": "external_ref",
    "lube_plans": "point_code",
    "pdm_plans": "point_code",
}
FAILURE_CODE_COLS = [
    ("kind", "problem | cause | remedy (blank = problem)"),
    ("code", "Up to 32 letters, digits or - _ . / (unique per kind)"),
    ("description", "Text"),
    ("equipment_type", "Equipment type it applies to, e.g. Pumps (optional; matches assets.equipment_type)"),
    ("category", "Grouping, e.g. Mechanical (optional)"),
    ("description_ar", "Arabic description (optional)"),
]
CUTTING_MEANING = {
    "cycle": "Production cycle; one cutting plan per cycle (its text is the plan title), e.g. Week 49",
    "grade": "Grade code of the paper machine (all rows of a cycle share one grade); optional",
    "customer": "Customer; use a code (Customer A), never the real name when the file goes through AI",
    "ref": "Order reference (optional)",
    "kind": "reel | sheet (blank = reel)",
    "width": "Width in whole mm",
    "length": "Sheet length in mm (required for sheet orders)",
    "qty": "Reels for a reel order, sheets for a sheet order (whole number)",
    "tol": "Tolerance % (optional)",
    "due": "YYYY-MM-DD (optional)",
    "unit": "Code of the sheeter or rewinder to make it on (optional; a sheet order needs a sheeter)",
}


def _src(name: str) -> str:
    return (SVC / name).read_text(encoding="utf-8")


def _assign(tree: ast.Module, name: str):
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                return ast.literal_eval(n.value)
    raise SystemExit(f"{name} not found")


def _placeholder(expr: str) -> str:
    if "seen" in expr:
        return "row"
    if "join" in expr:
        return "values"
    if "asset_code" in expr or "acode" in expr:
        return "asset_code"
    return re.sub(r"\W+", " ", expr).strip().split(" ")[-1].replace("upper", "value")


def _messages(text: str) -> list[str]:
    out = []
    for m in re.finditer(r"\b(?!warns\b|warnings\b)\w+\.append\(\s*(f?)\"([^\"]+)\"", text):
        msg = m.group(2)
        if m.group(1):
            msg = re.sub(r"\{([^{}]+)\}", lambda x: "<" + _placeholder(x.group(1)) + ">", msg)
        msg = msg.strip()
        if msg.endswith(":"):
            msg = msg.rstrip(": ") + ": <allowed values in the column meaning>"
        if msg and msg not in out:
            out.append(msg)
    return out


def _checks(kind: str) -> list[str]:
    file, funcs = CHECKS[kind]
    text = _src(file)
    tree = ast.parse(text)
    parts = []
    for n in tree.body:
        if not isinstance(n, ast.FunctionDef):
            continue
        if (funcs is None and not n.name.startswith("commit") and n.name != "validate_parts_history") or (funcs and n.name in funcs):
            parts.append(ast.get_source_segment(text, n) or "")
    msgs = _messages("\n".join(parts))
    if kind == "wo_history":
        msgs = [m for m in msgs if m not in HISTORY_PARTS_ONLY and "history work order" not in m]
    return msgs


def _cutting_checks() -> list[str]:
    """The cutting import returns error codes; their English wording is in the app's locale file."""
    text = (ROOT / "frontend" / "src" / "lib" / "locales" / "en.ts").read_text(encoding="utf-8")
    msgs = re.findall(r'"impErr_\w+":\s*"([^"]+)"', text)
    if not msgs:
        raise SystemExit("cutting import messages not found in en.ts")
    return [re.sub(r"\{\{(\w+)\}\}", r"<\1>", m).replace("“", '"').replace("”", '"') for m in msgs]


def collect() -> dict:
    templates = _assign(ast.parse(_src("imports.py")), "TEMPLATES")
    cut = ast.parse(_src("cutting_import.py"))
    cut_cols, head = _assign(cut, "COLS"), _assign(cut, "HEAD")
    out = {}
    for kind in ORDER:
        if kind == "cutting_orders":
            cols = [{"name": h, "key": c, "meaning": CUTTING_MEANING[c]} for c, h in zip(cut_cols, head["en"], strict=True)]
            checks = _cutting_checks()
            sheet = "Orders"
        else:
            raw = FAILURE_CODE_COLS if kind == "failure_codes" else templates[kind]
            cols = [{"name": c, "meaning": m} for c, m in raw]
            checks = _checks(kind)
            sheet = kind
        names = {c.get("key", c["name"]) for c in cols}
        required = sorted({m.split(" is required")[0] for m in checks if m.endswith(" is required") and m.split(" ")[0] in names})
        required = sorted(set(required) | set(EXTRA_REQUIRED.get(kind, [])))
        required = REQUIRED_OVERRIDE.get(kind, required)
        out[kind] = {
            "title": TITLES[kind],
            "file": f"{kind}_import_template.xlsx",
            "sheet": sheet,
            "where_in_app": WHERE[kind],
            "needs_first": NEEDS[kind],
            "unique": KEYS.get(kind),
            "required": required,
            "columns": cols,
            "app_checks": checks,
        }
    return out


def render(kind: str, d: dict, n: int) -> str:
    lines = [
        f"# {n}. `{kind}`: {d['title']}",
        "",
        "<!-- Generated by scripts/build_template_skill.py from the app's import code. Do not edit by hand. -->",
        "",
        f"- **File name:** `{d['file']}` (first sheet `{d['sheet']}`, row 1 = the column names below, data from row 2)",
        f"- **Imported in the app at:** {d['where_in_app']} (Preview first; nothing is saved while any row has an error)",
        f"- **Needs first:** {d['needs_first']}",
        f"- **Required columns:** {', '.join(f'`{r}`' for r in d['required']) or '—'}",
    ]
    if d["unique"]:
        lines.append(f"- **Unique in the file and in the plant:** `{d['unique']}`")
    lines += ["", "## Columns", "", "| Column (header) | Meaning / allowed values |", "|---|---|"]
    for c in d["columns"]:
        lines.append(f"| `{c['name']}` | {c['meaning'].replace('|', '/')} |")
    lines += ["", "## Checks the app makes (a row with any of these is rejected)", ""]
    lines += [f"- {m}" for m in d["app_checks"]]
    return "\n".join(lines) + "\n"


def build() -> dict[Path, str]:
    data = collect()
    files = {REF / "templates.json": json.dumps({"order": ORDER, "kinds": data}, indent=1, ensure_ascii=False) + "\n"}
    for i, kind in enumerate(ORDER, 1):
        files[REF / f"{kind}.md"] = render(kind, data[kind], i)
    return files


def main() -> None:
    files = build()
    if "--check" in sys.argv:
        stale = [p for p, t in files.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        if stale:
            raise SystemExit("Skill reference is out of date: python3 scripts/build_template_skill.py\n" + "\n".join(map(str, stale)))
        print("Skill reference is up to date.")
        return
    REF.mkdir(parents=True, exist_ok=True)
    for p, t in files.items():
        p.write_text(t, encoding="utf-8")
    print(f"Wrote {len(files)} files to {REF.relative_to(ROOT)}")
    if "--zip" in sys.argv:
        dest = Path(sys.argv[sys.argv.index("--zip") + 1]).resolve()
        dest.mkdir(parents=True, exist_ok=True)
        z = dest / "plantpulse-templates.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for p in sorted(SKILL.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    f.write(p, Path("plantpulse-templates") / p.relative_to(SKILL))
        print(f"Wrote {z}")


if __name__ == "__main__":
    main()
