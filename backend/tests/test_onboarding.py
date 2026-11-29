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
