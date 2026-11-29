"""Data onboarding (phase A): a plant administrator uploads raw data files and sends them to PlantPulse."""

from datetime import timedelta

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models.onboarding import OnboardingRequest
from app.models.system import Attachment, EmailOutbox
from app.services import onboarding
from app.services.common import utcnow
from tests.conftest import login

CSV = b"Equipment,Description\nP-101,Feed pump\n"
PDF = b"%PDF-1.4\n%test\n"


def _upload(api, rid, name="equipment.csv", data=CSV):
    return api.post(
        "/attachments", files={"file": (name, data, "application/octet-stream")}, data={"entity_type": "onboarding", "entity_id": rid}
    )


def _mails():
    with SessionLocal() as db:
        return list(db.execute(select(EmailOutbox).where(EmailOutbox.subject.contains("Data onboarding"))).scalars())


def test_request_upload_send_and_email(world):
    admin = world.api("admin")
    lst = admin.ok("get", "/onboarding")
    assert lst["items"] == [] and "assets" in lst["kinds"] and lst["max_files"] == 20 and lst["retention_days"] == 30
    r = admin.ok("post", "/onboarding", {"kinds": ["pm_plans", "assets"], "note": "Equipment list and PM sheets"}, status=201)
    assert r["number"] == "DO-0001" and r["status"] == "draft" and r["kinds"] == ["assets", "pm_plans"]  # import order
    assert admin.post(f"/onboarding/{r['id']}/send").status_code == 422  # no files yet
    assert _upload(admin, r["id"]).status_code == 201
    pdf = _upload(admin, r["id"], "pm.pdf", PDF).json()
    assert admin.delete(f"/attachments/{pdf['id']}").status_code == 204  # removable while a draft
    assert _upload(admin, r["id"], "pm.pdf", PDF).status_code == 201
    admin.ok("patch", f"/onboarding/{r['id']}", {"kinds": ["assets", "pm_plans", "other"]})

    s = admin.ok("post", f"/onboarding/{r['id']}/send")
    assert s["status"] == "sent" and s["sent_at"] and len(s["files"]) == 2
    (mail,) = _mails()
    assert mail.to_address == "sales@plantpulse-cmms.com" and "DO-0001" in mail.subject and "Plant One" in mail.subject
    assert "equipment.csv" in mail.body and "pm.pdf" in mail.body and "Equipment list and PM sheets" in mail.body
    assert "Feed pump" not in mail.body  # never the content of the files

    # Sent: no more files, no changes, no deleting; it can be cancelled.
    assert _upload(admin, r["id"]).status_code == 409
    assert admin.delete(f"/attachments/{s['files'][0]['id']}").status_code == 409
    assert admin.patch(f"/onboarding/{r['id']}", {"note": "x"}).status_code == 409
    assert admin.post(f"/onboarding/{r['id']}/send").status_code == 409
    c = admin.ok("post", f"/onboarding/{r['id']}/cancel")
    assert c["status"] == "cancelled" and c["files_deleted_on"]
    assert admin.post(f"/onboarding/{r['id']}/cancel").status_code == 409
    assert admin.ok("post", "/onboarding", {"kinds": ["parts"]}, status=201)["number"] == "DO-0002"


def test_only_plant_admins_of_the_same_plant(world):
    admin = world.api("admin")
    r = admin.ok("post", "/onboarding", {"kinds": ["assets"]}, status=201)
    assert _upload(admin, r["id"]).status_code == 201
    att = admin.ok("get", f"/onboarding/{r['id']}")["files"][0]
    for key in ("manager", "planner", "tech"):
        api = world.api(key)
        assert api.get("/onboarding").status_code == 403
        assert api.get(f"/attachments/{att['id']}/download").status_code == 403
    other = login(world.users["admin"].email, world.plant_b.id)  # the system administrator, in another plant
    assert other.get(f"/onboarding/{r['id']}").status_code == 404
    assert _upload(other, r["id"]).status_code == 404
    assert other.get(f"/attachments/{att['id']}/download").status_code == 404
    assert admin.post("/onboarding", {"kinds": ["nonsense"]}).status_code == 422


def test_limits_demo_and_no_mail_address(world, monkeypatch):
    admin = world.api("admin")
    r = admin.ok("post", "/onboarding", {"kinds": ["assets"]}, status=201)
    monkeypatch.setattr(onboarding, "MAX_FILES", 1)
    assert _upload(admin, r["id"]).status_code == 201
    assert _upload(admin, r["id"]).status_code == 422
    monkeypatch.setattr(onboarding, "MAX_FILES", 20)
    monkeypatch.setattr(onboarding, "MAX_TOTAL_MB", 0)
    assert _upload(admin, r["id"]).status_code == 422
    monkeypatch.setattr(get_settings(), "onboarding_email", "")
    admin.ok("post", f"/onboarding/{r['id']}/send")
    assert _mails() == []  # sent, but nobody to tell
    monkeypatch.setattr(get_settings(), "instance_label", "DEMO")
    assert admin.get("/onboarding").status_code == 404
    assert admin.post("/onboarding", {"kinds": ["assets"]}).status_code == 404
    assert _upload(admin, r["id"]).status_code == 404


def test_files_are_deleted_30_days_after_closing(world):
    admin = world.api("admin")
    closed = admin.ok("post", "/onboarding", {"kinds": ["assets"]}, status=201)
    _upload(admin, closed["id"])
    admin.ok("post", f"/onboarding/{closed['id']}/cancel")
    recent = admin.ok("post", "/onboarding", {"kinds": ["parts"]}, status=201)
    _upload(admin, recent["id"])
    old_draft = admin.ok("post", "/onboarding", {"kinds": ["pm_plans"]}, status=201)
    _upload(admin, old_draft["id"])
    with SessionLocal() as db, db.begin():
        db.get(OnboardingRequest, closed["id"]).closed_at = utcnow() - timedelta(days=31)
        db.get(OnboardingRequest, old_draft["id"]).created_at = utcnow() - timedelta(days=31)
    with SessionLocal() as db, db.begin():
        assert onboarding.purge(db) == {"requests": 2, "files_deleted": 2, "drafts_cancelled": 1}
    with SessionLocal() as db, db.begin():
        assert onboarding.purge(db)["requests"] == 0  # once
    gone = admin.ok("get", f"/onboarding/{closed['id']}")
    assert gone["files"] == [] and gone["files_purged_at"] and gone["status"] == "cancelled"
    assert admin.ok("get", f"/onboarding/{old_draft['id']}")["status"] == "cancelled"
    assert len(admin.ok("get", f"/onboarding/{recent['id']}")["files"]) == 1
    with SessionLocal() as db:
        deleted = db.execute(select(Attachment).where(Attachment.entity_type == "onboarding", Attachment.deleted_at.is_not(None))).scalars()
        assert len(list(deleted)) == 2


# ---------------------------------------------------------------- phase B

SUPPORT = "sales@plantpulse-cmms.com"


def _skill_file(kind, rows, tmp_path):
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools" / "skills" / "plantpulse-templates" / "scripts" / "make_templates.py"
    spec = importlib.util.spec_from_file_location("make_templates", path)
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    name = mk.SPEC["kinds"][kind]["file"]
    mk.write(kind, rows, tmp_path / name)
    return name, (tmp_path / name).read_bytes()


def _sent_request(admin):
    r = admin.ok("post", "/onboarding", {"kinds": ["assets", "pm_plans"], "note": "PM1"}, status=201)
    _upload(admin, r["id"])
    return admin.ok("post", f"/onboarding/{r['id']}/send")


def _template(api, rid, name, data):
    return api.post(f"/onboarding/{rid}/templates", files={"file": (name, data, "application/octet-stream")})


def test_support_prepares_and_the_plant_imports(world, tmp_path):
    admin = world.api("admin")
    draft = admin.ok("post", "/onboarding", {"kinds": ["parts"]}, status=201)
    r = _sent_request(admin)
    assert admin.post(f"/onboarding/{draft['id']}/support").status_code == 409  # not sent yet

    g = admin.ok("post", f"/onboarding/{r['id']}/support")
    assert g["active"] and g["until"] and g["email"] == SUPPORT
    assert g["temp_password"]  # no e-mail in tests: shown once to the administrator
    assert admin.ok("get", "/onboarding")["support"]["active"]
    sup = login(SUPPORT, world.plant.id, g["temp_password"])

    # Support sees the sent request only, reads its raw files, and nothing else of the plant.
    items = sup.ok("get", "/onboarding")["items"]
    assert [i["number"] for i in items] == [r["number"]]
    assert sup.get(f"/onboarding/{draft['id']}").status_code == 404
    old = _sent_request(admin)
    admin.ok("post", f"/onboarding/{old['id']}/cancel")  # closed: support no longer sees it or its files
    assert sup.get(f"/onboarding/{old['id']}").status_code == 404
    assert sup.get(f"/attachments/{old['files'][0]['id']}/download").status_code == 404
    assert sup.get(f"/attachments/{r['files'][0]['id']}/download").status_code == 200
    for url in ("/assets", "/work-orders", "/users"):
        assert sup.get(url).status_code == 403, url
    assert sup.post("/onboarding", {"kinds": ["assets"]}).status_code == 403
    assert sup.post(f"/onboarding/{r['id']}/cancel").status_code == 403
    assert sup.post(f"/onboarding/{r['id']}/support").status_code == 403

    assets = [
        {"code": "PM1", "name": "Paper machine 1", "department_code": "PM", "level": "production_line"},
        {"code": "PM1-VP1", "name": "Vacuum pump 1", "department_code": "PM", "parent_code": "PM1", "level": "unit"},
    ]
    pm = [{"asset_code": "PM1-VP1", "frequency": "monthly", "task": "Check seal water", "trade": "Mechanical"}]
    a_name, a_data = _skill_file("assets", assets, tmp_path)
    p_name, p_data = _skill_file("pm_plans", pm, tmp_path)
    assert _template(sup, r["id"], "equipment.xlsx", a_data).status_code == 422  # not a template name
    assert _template(sup, r["id"], "pm_plans_import_template.xlsx", a_data).status_code == 422  # asset columns
    assert _template(sup, r["id"], p_name, p_data).status_code == 201
    assert _template(sup, r["id"], a_name, a_data).status_code == 201
    one = sup.ok("get", f"/onboarding/{r['id']}")
    assert one["status"] == "in_preparation"
    t = one["templates"]
    assert [x["kind"] for x in t] == ["assets", "pm_plans"]  # import order, not upload order
    assert t[1]["waits_for"] == ["assets"] and t[0]["waits_for"] == []
    assert sup.ok("post", f"/onboarding/{r['id']}/templates/{t[0]['id']}/preview")["invalid"] == 0
    assert sup.post(f"/onboarding/{r['id']}/templates/{t[0]['id']}/import").status_code == 409  # not ready yet

    sup.ok("post", f"/onboarding/{r['id']}/ready")
    with SessionLocal() as db:
        from app.models.system import Notification

        assert db.execute(select(Notification).where(Notification.kind == "onboarding")).scalars().first() is not None
    assert sup.post(f"/onboarding/{r['id']}/templates/{t[0]['id']}/import").status_code == 403  # support never imports
    assert admin.post(f"/onboarding/{r['id']}/templates/{t[1]['id']}/import").status_code == 409  # waits for assets
    assert admin.ok("post", f"/onboarding/{r['id']}/templates/{t[0]['id']}/import")["created"] == 2
    assert admin.post(f"/onboarding/{r['id']}/templates/{t[0]['id']}/import").status_code == 409  # once
    assert sup.delete(f"/onboarding/{r['id']}/templates/{t[0]['id']}").status_code == 409  # imported: stays
    done = admin.ok("post", f"/onboarding/{r['id']}/templates/{t[1]['id']}/import")
    assert done["status"] == "imported" and done["closed_at"] and done["files_deleted_on"]
    assert admin.get("/pm/plans").json()["total"] == 1
    # The last open request is done: support is out at once.
    assert sup.get("/onboarding").status_code == 403
    assert not admin.ok("get", "/onboarding")["support"]["active"]


def test_support_access_ends_by_itself_and_can_be_ended(world, tmp_path):
    admin = world.api("admin")
    r = _sent_request(admin)
    pw = admin.ok("post", f"/onboarding/{r['id']}/support")["temp_password"]
    sup = login(SUPPORT, world.plant.id, pw)
    assert sup.get("/onboarding").status_code == 200
    # Not on the roster or the skills matrix.
    with SessionLocal() as db:
        from app.models.tenancy import Plant
        from app.services import roster_import

        assert SUPPORT not in {u.email for u in roster_import._people(db, db.get(Plant, world.plant.id))}
    # The end date passes: no access, even with a live session; the job then switches the membership off.
    with SessionLocal() as db, db.begin():
        from app.models.identity import Membership, User

        uid = db.execute(select(User.id).where(User.email == SUPPORT)).scalar_one()
        m = db.execute(select(Membership).where(Membership.user_id == uid)).scalar_one()
        m.expires_at = utcnow() - timedelta(minutes=1)
    assert sup.get("/onboarding").status_code == 403
    with SessionLocal() as db, db.begin():
        assert onboarding.expire_support(db) == 1
    # Let in again (14 more days), then ended by the administrator.
    pw = admin.ok("post", f"/onboarding/{r['id']}/support")["temp_password"]
    sup = login(SUPPORT, world.plant.id, pw)
    assert sup.get("/onboarding").status_code == 200
    assert not admin.ok("delete", "/onboarding/support")["active"]
    assert sup.get("/onboarding").status_code == 403
    # Cancelling the only open request also ends it.
    admin.ok("post", f"/onboarding/{r['id']}/support")
    admin.ok("post", f"/onboarding/{r['id']}/cancel")
    assert not admin.ok("get", "/onboarding")["support"]["active"]


def test_raw_and_prepared_files_stay_apart(world):
    admin = world.api("admin")
    r = _sent_request(admin)
    bad = admin.post(
        "/attachments",
        files={"file": ("assets_import_template.csv", CSV, "application/octet-stream")},
        data={"entity_type": "onboarding", "entity_id": r["id"], "category": "template"},
    )
    assert bad.status_code in (409, 422)  # sent: no raw files; and never a prepared file through /attachments
    monkey = get_settings()
    old = monkey.onboarding_email
    monkey.onboarding_email = ""
    try:
        assert admin.post(f"/onboarding/{r['id']}/support").status_code == 422
    finally:
        monkey.onboarding_email = old


def test_support_gets_a_password_link_where_mail_works(world, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(s, "smtp_from", "no-reply@example.com")
    monkeypatch.setattr(s, "public_url", "https://app.example.com")
    admin = world.api("admin")
    r = _sent_request(admin)
    g = admin.ok("post", f"/onboarding/{r['id']}/support")
    assert g["temp_password"] is None  # nobody sees a password: support chooses it from the link
    with SessionLocal() as db:
        mails = list(db.execute(select(EmailOutbox).where(EmailOutbox.to_address == SUPPORT)).scalars())
    subjects = " | ".join(m.subject for m in mails)
    assert "Reset your password" in subjects and "Support access to Plant One" in subjects
