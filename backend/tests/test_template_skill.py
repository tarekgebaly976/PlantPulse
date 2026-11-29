"""The Claude skill for raw plant data (tools/skills/plantpulse-templates): its reference is up to date with the
import code, and the files its script writes pass the app's import previews and commit, in its import order."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "tools" / "skills" / "plantpulse-templates"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _maker():
    return _load("make_templates", SKILL / "scripts" / "make_templates.py")


def test_skill_reference_is_up_to_date():
    build = _load("build_template_skill", ROOT / "scripts" / "build_template_skill.py")
    stale = [str(p) for p, t in build.build().items() if not p.exists() or p.read_text(encoding="utf-8") != t]
    assert not stale, "run: python3 scripts/build_template_skill.py"


def test_skill_reference_covers_every_app_template():
    from app.services import imports

    spec = json.loads((SKILL / "reference" / "templates.json").read_text(encoding="utf-8"))
    for kind, cols in imports.TEMPLATES.items():
        assert [c["name"] for c in spec["kinds"][kind]["columns"]] == [c for c, _ in cols]
        assert kind in spec["order"]


ROWS = {
    "assets": [
        {"code": "PM1", "name": "Paper machine 1", "department_code": "PM", "level": "production_line", "criticality": "A"},
        {"code": "PM1-DRY", "name": "Dryer section", "department_code": "PM", "parent_code": "PM1", "level": "unit"},
        {
            "code": "PM1-DRY-VP1",
            "name": "Vacuum pump 1",
            "department_code": "PM",
            "parent_code": "PM1-DRY",
            "level": "assembly",
            "criticality": "B",
            "install_date": "2019-04-01",
            "equipment_type": "Pumps",
        },
    ],
    "parts": [
        {
            "code": "BRG-6312",
            "description": "Bearing 6312 C3",
            "uom": "EA",
            "min_qty": 2,
            "max_qty": 6,
            "unit_price": 150,
            "qty_on_hand": 4,
        },
    ],
    "pm_plans": [
        {
            "asset_code": "PM1-DRY-VP1",
            "frequency": "monthly",
            "task": "1. Check vibration 2. Check seal water",
            "trade": "Mechanical",
            "duration_min": 30,
            "crew": 1,
            "shutdown_required": "no",
        },
    ],
    "lube_plans": [
        {
            "asset_code": "PM1-DRY-VP1",
            "component": "DE bearing",
            "lubricant_code": "EP2",
            "lubricant_name": "Grease EP 2",
            "lubricant_type": "grease",
            "quantity": 20,
            "unit": "g",
            "frequency": "weekly",
        },
    ],
    "pdm_plans": [
        {
            "asset_code": "PM1-DRY-VP1",
            "point_name": "Motor DE vibration",
            "technique": "vibration",
            "unit": "mm/s",
            "frequency": "monthly",
            "warning_high": 4.5,
            "alarm_high": 7.1,
        },
    ],
    "wo_history": [
        {
            "external_ref": "OLD-1001",
            "asset_code": "PM1-DRY-VP1",
            "type": "breakdown",
            "title": "Seal leak",
            "breakdown": "yes",
            "reported_at": "2026-03-02 08:15",
            "completed_at": "2026-03-02 12:45",
        },
    ],
    "parts_history": [
        {"wo_external_ref": "OLD-1001", "part_code": "BRG-6312", "quantity": 1, "used_on": "2026-03-02"},
    ],
}
ENDPOINT = {"assets": "/imports/assets", "parts": "/imports/parts"}


def test_skill_files_pass_the_app_import(world, tmp_path):
    mk = _maker()
    api = world.api("admin")
    for kind in [k for k in mk.SPEC["order"] if k in ROWS]:
        assert mk.check(kind, ROWS[kind]) == []
        name = mk.SPEC["kinds"][kind]["file"]
        mk.write(kind, ROWS[kind], tmp_path / name)
        files = {"file": (name, (tmp_path / name).read_bytes(), XLSX)}
        base = ENDPOINT.get(kind, f"/imports/{kind}")
        p = api.ok("post", f"{base}/preview", files=files)
        assert p["invalid"] == 0, (kind, p["errors"])
        api.ok("post", f"{base}/commit", files=files)


def test_skill_script_reports_local_problems():
    mk = _maker()
    probs = mk.check(
        "assets",
        [
            {"code": "A1", "name": "x", "department_code": "PM", "level": "unit", "install_date": "01/02/2020", "colour": "red"},
            {"code": "a1", "department_code": "PM", "level": "unit"},
        ],
    )
    text = "\n".join(probs)
    assert "unknown columns" in text and "colour" in text
    assert "install_date must be YYYY-MM-DD" in text
    assert "row 3: name is required" in text and "duplicate code" in text
    cut = mk.check("cutting_orders", [{"Cycle": "Week 49", "Type": "reel", "Width (mm)": 1500}])
    assert cut == ["row 2: Quantity is required"]
