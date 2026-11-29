"""Data onboarding requests (phase A): a plant administrator uploads the plant's raw data files and sends them to
PlantPulse, which is told by e-mail (request number and file list only, never the files). PlantPulse prepares the
import templates; the plant previews and imports them itself. Files are deleted 30 days after the request is
closed, and the files of a draft that was never sent 30 days after it was started."""

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.models.enums import DeliveryStatus
from app.models.onboarding import OnboardingRequest
from app.models.system import Attachment, EmailOutbox
from app.models.tenancy import Plant
from app.services.common import audit, utcnow
from app.services.storage import get_storage

# What the files hold (the import templates of the PlantPulse skill, plus users / rosters and anything else).
KINDS = (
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
    "users",
    "roster",
    "other",
)
MAX_FILES = 20
MAX_TOTAL_MB = 50
RETENTION_DAYS = 30
OPEN = ("draft", "sent", "in_preparation", "ready")


def enabled() -> None:
    if not get_settings().onboarding_enabled:
        raise DomainError("Data onboarding is not available on the demo", "onboarding_disabled", 404)


def get(db: Session, plant_id: uuid.UUID, rid: uuid.UUID) -> OnboardingRequest:
    r = db.get(OnboardingRequest, rid)
    if r is None or r.plant_id != plant_id:
        raise DomainError("Request not found", "not_found", 404)
    return r


def files(db: Session, r: OnboardingRequest) -> list[Attachment]:
    return list(
        db.execute(
            select(Attachment)
            .where(
                Attachment.plant_id == r.plant_id,
                Attachment.entity_type == "onboarding",
                Attachment.entity_id == r.id,
                Attachment.deleted_at.is_(None),
            )
            .order_by(Attachment.created_at)
        ).scalars()
    )


def _kinds(kinds: list[str]) -> list[str]:
    bad = [k for k in kinds if k not in KINDS]
    if bad:
        raise DomainError(f"Unknown data type: {', '.join(bad)}", "onboarding_kind", 422)
    return [k for k in KINDS if k in set(kinds)]


def create(db: Session, plant: Plant, kinds: list[str], note: str | None, user_id: uuid.UUID) -> OnboardingRequest:
    n = (db.execute(select(func.count()).select_from(OnboardingRequest).where(OnboardingRequest.plant_id == plant.id)).scalar() or 0) + 1
    r = OnboardingRequest(
        plant_id=plant.id, number=f"DO-{n:04d}", kinds=_kinds(kinds), note=(note or "").strip()[:4000] or None, created_by_id=user_id
    )
    db.add(r)
    db.flush()
    audit(db, "onboarding.create", user_id=user_id, plant_id=plant.id, entity_type="onboarding", entity_id=r.id, data={"number": r.number})
    return r


def update(db: Session, r: OnboardingRequest, kinds: list[str] | None, note: str | None, user_id: uuid.UUID) -> None:
    if r.status != "draft":
        raise DomainError("Only a request that was not sent yet can be changed", "onboarding_not_draft", 409)
    if kinds is not None:
        r.kinds = _kinds(kinds)
    if note is not None:
        r.note = note.strip()[:4000] or None
    audit(db, "onboarding.update", user_id=user_id, plant_id=r.plant_id, entity_type="onboarding", entity_id=r.id)


def check_upload(db: Session, r: OnboardingRequest, size: int) -> None:
    """Called by the attachment upload before the file is stored."""
    if r.status != "draft":
        raise DomainError("Files can only be added before the request is sent", "onboarding_not_draft", 409)
    have = files(db, r)
    if len(have) >= MAX_FILES:
        raise DomainError(f"At most {MAX_FILES} files in one request", "onboarding_files", 422)
    if sum(a.size_bytes for a in have) + size > MAX_TOTAL_MB * 1024 * 1024:
        raise DomainError(f"At most {MAX_TOTAL_MB} MB in one request", "onboarding_size", 422)


def check_delete(r: OnboardingRequest) -> None:
    if r.status != "draft":
        raise DomainError("Files can only be removed before the request is sent", "onboarding_not_draft", 409)


def _mb(n: int) -> str:
    return f"{n / 1024 / 1024:.1f} MB"


def send(db: Session, plant: Plant, r: OnboardingRequest, user_id: uuid.UUID, user_email: str) -> None:
    if r.status != "draft":
        raise DomainError("This request was already sent", "onboarding_not_draft", 409)
    fs = files(db, r)
    if not fs:
        raise DomainError("Add at least one file first", "onboarding_no_files", 422)
    if not r.kinds:
        raise DomainError("Choose what the files hold", "onboarding_no_kinds", 422)
    r.status, r.sent_at = "sent", utcnow()
    s = get_settings()
    to = s.onboarding_email.strip()
    if to:
        where = s.public_url or "(no public address set)"
        label = f"{s.instance_label.strip()} · " if s.instance_label.strip() else ""
        lines = [
            f"New data onboarding request {r.number}",
            "",
            f"Installation: {where}",
            f"Plant: {plant.code} · {plant.name}",
            f"Sent by: {user_email}",
            f"Data: {', '.join(r.kinds)}",
            f"Files ({len(fs)}, {_mb(sum(a.size_bytes for a in fs))}):",
            *[f"  - {a.filename} ({_mb(a.size_bytes)})" for a in fs],
        ]
        if r.note:
            lines += ["", "Note:", r.note]
        lines += ["", "The files stay on the plant's PlantPulse; they are not attached to this e-mail."]
        db.add(
            EmailOutbox(
                to_address=to,
                subject=f"[PlantPulse] {label}Data onboarding {r.number} – {plant.name}"[:200],
                body="\n".join(lines),
                status=DeliveryStatus.PENDING if s.email_enabled else DeliveryStatus.DISABLED,
                next_attempt_at=utcnow(),
                created_at=utcnow(),
            )
        )
    audit(
        db,
        "onboarding.send",
        user_id=user_id,
        plant_id=plant.id,
        entity_type="onboarding",
        entity_id=r.id,
        data={"number": r.number, "files": len(fs), "to": to or None},
    )


def cancel(db: Session, r: OnboardingRequest, user_id: uuid.UUID) -> None:
    if r.status not in ("draft", "sent"):
        raise DomainError("Only a draft or a sent request can be cancelled", "onboarding_cancel", 409)
    r.status, r.closed_at = "cancelled", utcnow()
    audit(db, "onboarding.cancel", user_id=user_id, plant_id=r.plant_id, entity_type="onboarding", entity_id=r.id)


def out(db: Session, r: OnboardingRequest) -> dict[str, Any]:
    fs = files(db, r)
    purge_on = None
    if r.closed_at and not r.files_purged_at:
        purge_on = (r.closed_at + timedelta(days=RETENTION_DAYS)).date()
    elif r.status == "draft":
        purge_on = (r.created_at + timedelta(days=RETENTION_DAYS)).date() if r.created_at else None
    return {
        "id": r.id,
        "number": r.number,
        "kinds": r.kinds,
        "note": r.note,
        "status": r.status,
        "created_at": r.created_at,
        "sent_at": r.sent_at,
        "closed_at": r.closed_at,
        "files_purged_at": r.files_purged_at,
        "files_deleted_on": purge_on,
        "files": [{"id": a.id, "filename": a.filename, "size_bytes": a.size_bytes, "created_at": a.created_at} for a in fs],
        "total_bytes": sum(a.size_bytes for a in fs),
    }


def purge(db: Session) -> dict[str, int]:
    """Delete the files of requests closed more than 30 days ago and of drafts never sent within 30 days (which are
    then cancelled). The request and its audit trail stay."""
    cutoff = utcnow() - timedelta(days=RETENTION_DAYS)
    stale_drafts = list(
        db.execute(select(OnboardingRequest).where(OnboardingRequest.status == "draft", OnboardingRequest.created_at < cutoff)).scalars()
    )
    for r in stale_drafts:
        r.status, r.closed_at = "cancelled", utcnow()
    db.flush()
    due = list(
        db.execute(
            select(OnboardingRequest).where(
                OnboardingRequest.files_purged_at.is_(None),
                OnboardingRequest.closed_at.is_not(None),
                (OnboardingRequest.closed_at < cutoff) | OnboardingRequest.id.in_([r.id for r in stale_drafts]),
            )
        ).scalars()
    )
    st, deleted = get_storage(), 0
    for r in due:
        fs = files(db, r)
        for a in fs:
            st.delete(a.storage_key)
            a.deleted_at = utcnow()
            deleted += 1
        r.files_purged_at = utcnow()
        audit(db, "onboarding.files_deleted", plant_id=r.plant_id, entity_type="onboarding", entity_id=r.id, data={"files": len(fs)})
    return {"requests": len(due), "files_deleted": deleted, "drafts_cancelled": len(stale_drafts)}
