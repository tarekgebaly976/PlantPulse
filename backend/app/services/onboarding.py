"""Data onboarding requests.

Phase A: a plant administrator uploads the plant's raw data files and sends them to PlantPulse, which is told by
e-mail (request number and file list only, never the files).
Phase B: the administrator lets PlantPulse support into the plant for 14 days (a membership with the support role
that ends by itself). Support downloads the raw files and uploads the prepared import files (`<kind>_import_template`
.xlsx/.csv, the names the PlantPulse templates skill writes); the plant previews each one with the app's own import
checks and imports it, in an order where every file comes after the ones it needs. Support never imports.
Files are deleted 30 days after the request is closed, and the files of a draft never sent 30 days after it was
started."""

import csv
import io
import re
import secrets
import uuid
from datetime import timedelta
from typing import Any

from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.permissions import SUPPORT_ROLE
from app.core.security import hash_password
from app.models.enums import DeliveryStatus
from app.models.identity import Membership, Role, User
from app.models.onboarding import OnboardingRequest
from app.models.system import Attachment, EmailOutbox
from app.models.tenancy import Plant
from app.services import imports as imp
from app.services import password_reset as pwreset
from app.services.common import audit, utcnow
from app.services.notifications import notify_permission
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
WITH_SUPPORT = ("sent", "in_preparation", "ready")  # PlantPulse is working on it
SUPPORT_DAYS = 14
RAW, TEMPLATE = "document", "template"  # attachment categories: the plant's raw files / the prepared import files

# Prepared import files, in import order. Imported here with the app's own import checks:
IMPORT_ORDER = ("assets", "parts", "pm_plans", "lube_plans", "pdm_plans", "shutdown_plan", "wo_history", "parts_history", "work_orders")
# Prepared on the same request but imported on their own page (other import screens):
OWN_PAGE = {"failure_codes": "/admin", "cutting_orders": "/operations/cutting"}
# A file waits until every file of these kinds in the same request is imported.
NEEDS = {
    "pm_plans": ("assets",),
    "lube_plans": ("assets",),
    "pdm_plans": ("assets",),
    "shutdown_plan": ("assets",),
    "wo_history": ("assets",),
    "parts_history": ("wo_history", "parts"),
    "work_orders": ("assets", "pm_plans", "pdm_plans"),
}
TEMPLATE_NAME = re.compile(r"^(?P<kind>[a-z_]+?)_import_template\b.*\.(xlsx|csv)$", re.IGNORECASE)


def enabled() -> None:
    if not get_settings().onboarding_enabled:
        raise DomainError("Data onboarding is not available on the demo", "onboarding_disabled", 404)


def get(db: Session, plant_id: uuid.UUID, rid: uuid.UUID) -> OnboardingRequest:
    r = db.get(OnboardingRequest, rid)
    if r is None or r.plant_id != plant_id:
        raise DomainError("Request not found", "not_found", 404)
    return r


def files(db: Session, r: OnboardingRequest, category: str | None = RAW) -> list[Attachment]:
    """The plant's raw files (default), the prepared import files (TEMPLATE) or all (None)."""
    q = select(Attachment).where(
        Attachment.plant_id == r.plant_id,
        Attachment.entity_type == "onboarding",
        Attachment.entity_id == r.id,
        Attachment.deleted_at.is_(None),
    )
    if category:
        q = q.where(Attachment.category == category)
    return list(db.execute(q.order_by(Attachment.created_at)).scalars())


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
    if r.status not in OPEN:
        raise DomainError("This request is already closed", "onboarding_cancel", 409)
    r.status, r.closed_at = "cancelled", utcnow()
    audit(db, "onboarding.cancel", user_id=user_id, plant_id=r.plant_id, entity_type="onboarding", entity_id=r.id)
    _end_support_if_idle(db, r.plant_id, user_id)


def _file(a: Attachment) -> dict[str, Any]:
    return {"id": a.id, "filename": a.filename, "size_bytes": a.size_bytes, "created_at": a.created_at}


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
        "ready_at": r.ready_at,
        "closed_at": r.closed_at,
        "files_purged_at": r.files_purged_at,
        "files_deleted_on": purge_on,
        "files": [_file(a) for a in fs],
        "total_bytes": sum(a.size_bytes for a in fs),
        "templates": templates(db, r),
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
        fs = files(db, r, None)
        for a in fs:
            st.delete(a.storage_key)
            a.deleted_at = utcnow()
            deleted += 1
        r.files_purged_at = utcnow()
        audit(db, "onboarding.files_deleted", plant_id=r.plant_id, entity_type="onboarding", entity_id=r.id, data={"files": len(fs)})
    return {"requests": len(due), "files_deleted": deleted, "drafts_cancelled": len(stale_drafts)}


# ---------------------------------------------------------------- phase B: PlantPulse support access


def _support_role(db: Session) -> Role:
    return db.execute(select(Role).where(Role.code == SUPPORT_ROLE)).scalar_one()


def _support_membership(db: Session, plant_id: uuid.UUID) -> Membership | None:
    to = get_settings().onboarding_email.strip().lower()
    if not to:
        return None
    return db.execute(
        select(Membership)
        .join(User, User.id == Membership.user_id)
        .where(Membership.plant_id == plant_id, func.lower(User.email) == to, Membership.role_id == _support_role(db).id)
    ).scalar_one_or_none()


def support_status(db: Session, plant_id: uuid.UUID) -> dict[str, Any]:
    m = _support_membership(db, plant_id)
    active = bool(m and m.is_active and m.expires_at and m.expires_at > utcnow())
    return {"email": get_settings().onboarding_email.strip() or None, "active": active, "until": m.expires_at if active and m else None}


def _mail(to: str, subject: str, body: str) -> EmailOutbox:
    s = get_settings()
    return EmailOutbox(
        to_address=to,
        subject=subject[:200],
        body=body,
        status=DeliveryStatus.PENDING if s.email_enabled else DeliveryStatus.DISABLED,
        next_attempt_at=utcnow(),
        created_at=utcnow(),
    )


def _temp_password() -> str:
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        pw = "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))
        if any(c.islower() for c in pw) and any(c.isupper() for c in pw) and any(c.isdigit() for c in pw):
            return pw


def grant_support(db: Session, plant: Plant, r: OnboardingRequest, user_id: uuid.UUID) -> dict[str, Any]:
    """Let PlantPulse support into this plant for 14 days (or 14 more days). Returns the support status and, where the
    installation cannot send a password link (no e-mail, e.g. a test copy), a temporary password shown once."""
    s = get_settings()
    to = s.onboarding_email.strip()
    if not to:
        raise DomainError("No PlantPulse support address is set on this installation", "onboarding_no_support", 422)
    if r.status not in WITH_SUPPORT:
        raise DomainError("Support can be let in only while PlantPulse works on a sent request", "onboarding_support_status", 409)
    user = db.execute(select(User).where(func.lower(User.email) == to.lower())).scalar_one_or_none()
    new_user = user is None
    if user is None:
        user = User(
            organization_id=plant.organization_id,
            email=to,
            full_name="PlantPulse support",
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(user)
        db.flush()
    elif user.organization_id != plant.organization_id or user.is_system_admin:
        raise DomainError(f"{to} is already used by another account here", "onboarding_support_user", 409)
    role = _support_role(db)
    m = db.execute(select(Membership).where(Membership.user_id == user.id, Membership.plant_id == plant.id)).scalar_one_or_none()
    if m is not None and m.role_id != role.id:
        raise DomainError(f"{to} is already a member of this plant with another role", "onboarding_support_user", 409)
    until = utcnow() + timedelta(days=SUPPORT_DAYS)
    if m is None:
        m = Membership(user_id=user.id, plant_id=plant.id, role_id=role.id, department_id=None)
        db.add(m)
    m.is_active, m.expires_at = True, until
    user.is_active = True
    db.flush()
    temp = None
    if s.password_reset_enabled:
        if new_user or user.last_login_at is None:
            pwreset.request_reset(db, to, None)  # a link to choose the password
    else:
        temp = _temp_password()
        user.password_hash, user.password_changed_at = hash_password(temp), utcnow()
    where = s.public_url or "(no public address set)"
    db.add(
        _mail(
            to,
            f"[PlantPulse] Support access to {plant.name} until {until:%Y-%m-%d}",
            f"{plant.code} · {plant.name} let PlantPulse support in for data onboarding request {r.number}.\n\n"
            f"Address: {where}\nAccount: {to}\nAccess ends: {until:%Y-%m-%d %H:%M} UTC\n\n"
            "Open Data onboarding, download the files, upload the prepared import files and press 'Ready for review'.",
        )
    )
    audit(
        db,
        "onboarding.support_grant",
        user_id=user_id,
        plant_id=plant.id,
        entity_type="onboarding",
        entity_id=r.id,
        data={"until": until.isoformat()},
    )
    return support_status(db, plant.id) | {"temp_password": temp}


def end_support(db: Session, plant_id: uuid.UUID, user_id: uuid.UUID | None) -> bool:
    m = _support_membership(db, plant_id)
    if m is None or not m.is_active:
        return False
    m.is_active, m.expires_at = False, utcnow()
    audit(db, "onboarding.support_end", user_id=user_id, plant_id=plant_id)
    return True


def _end_support_if_idle(db: Session, plant_id: uuid.UUID, user_id: uuid.UUID | None) -> None:
    db.flush()
    busy = db.execute(
        select(func.count())
        .select_from(OnboardingRequest)
        .where(OnboardingRequest.plant_id == plant_id, OnboardingRequest.status.in_(WITH_SUPPORT))
    ).scalar()
    if not busy:
        end_support(db, plant_id, user_id)


def expire_support(db: Session) -> int:
    """Time-limited memberships past their end are switched off (access already stops at the end: see api/deps.py)."""
    rows = list(
        db.execute(
            select(Membership).where(Membership.is_active.is_(True), Membership.expires_at.is_not(None), Membership.expires_at <= utcnow())
        ).scalars()
    )
    for m in rows:
        m.is_active = False
        audit(db, "onboarding.support_expired", plant_id=m.plant_id, data={"user": m.user_id})
    return len(rows)


# ---------------------------------------------------------------- phase B: prepared import files


def _header(filename: str, content: bytes) -> list[str]:
    if filename.lower().endswith(".csv"):
        first = next(csv.reader(io.StringIO(content.decode("utf-8-sig"))), [])
        return [h.strip().lower() for h in first if h and h.strip()]
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    row = next(wb.worksheets[0].iter_rows(values_only=True, max_row=1), ())
    return [str(h).strip().lower() for h in row if h is not None and str(h).strip()]


def template_kind(filename: str, content: bytes) -> str:
    """The kind of a prepared import file, from its name and checked against its column names."""
    m = TEMPLATE_NAME.match(filename)
    kind = m.group("kind").lower() if m else None
    if kind not in IMPORT_ORDER and kind not in OWN_PAGE:
        raise DomainError(
            "Name the file <kind>_import_template.xlsx (e.g. assets_import_template.xlsx), as the PlantPulse templates write it",
            "onboarding_template_name",
            422,
        )
    if kind in IMPORT_ORDER:
        try:
            head = _header(filename, content)
        except Exception as e:  # noqa: BLE001 - unreadable spreadsheet
            raise DomainError(f"Could not read the file: {type(e).__name__}", "onboarding_template_read", 422) from e
        allowed = {c for c, _ in imp.TEMPLATES[kind]}
        extra = [h for h in head if h not in allowed]
        if not head or extra:
            raise DomainError(
                f"The columns do not match the {kind} template" + (f": {', '.join(extra[:5])}" if extra else ""),
                "onboarding_template_columns",
                422,
            )
    return kind


def _kind_of(a: Attachment) -> str:
    m = TEMPLATE_NAME.match(a.filename)
    return m.group("kind").lower() if m else "other"


def templates(db: Session, r: OnboardingRequest) -> list[dict[str, Any]]:
    """Prepared import files in import order, with what each one waits for."""
    fs = files(db, r, TEMPLATE)
    rank = {k: i for i, k in enumerate((*IMPORT_ORDER, *OWN_PAGE))}
    fs.sort(key=lambda a: (rank.get(_kind_of(a), 99), a.created_at))
    done = r.imported or {}
    pending_kinds = {_kind_of(a) for a in fs if str(a.id) not in done}
    out = []
    for a in fs:
        kind = _kind_of(a)
        info = done.get(str(a.id))
        waits = [] if info else [k for k in NEEDS.get(kind, ()) if k in pending_kinds]
        out.append(
            _file(a)
            | {
                "kind": kind,
                "importable": kind in IMPORT_ORDER,
                "own_page": OWN_PAGE.get(kind),
                "waits_for": waits,
                "imported": info,
            }
        )
    return out


def template(db: Session, r: OnboardingRequest, aid: uuid.UUID) -> Attachment:
    a = db.get(Attachment, aid)
    if a is None or a.entity_type != "onboarding" or a.entity_id != r.id or a.category != TEMPLATE or a.deleted_at is not None:
        raise DomainError("Import file not found", "not_found", 404)
    return a


def read_template(a: Attachment) -> bytes:
    f = get_storage().open(a.storage_key)
    try:
        return f.read()
    finally:
        f.close()


def check_template_upload(db: Session, r: OnboardingRequest, size: int) -> None:
    if r.status not in WITH_SUPPORT:
        raise DomainError("Import files can be added only while the request is being prepared", "onboarding_template_status", 409)
    if len(files(db, r, TEMPLATE)) >= MAX_FILES:
        raise DomainError(f"At most {MAX_FILES} import files in one request", "onboarding_files", 422)
    if size > 10 * 1024 * 1024:
        raise DomainError("An import file can be at most 10 MB", "onboarding_size", 422)


def template_added(db: Session, r: OnboardingRequest, a: Attachment, user_id: uuid.UUID) -> None:
    if r.status == "sent":
        r.status = "in_preparation"
    audit(
        db,
        "onboarding.template_add",
        user_id=user_id,
        plant_id=r.plant_id,
        entity_type="onboarding",
        entity_id=r.id,
        data={"file": a.filename},
    )


def delete_template(db: Session, r: OnboardingRequest, a: Attachment, user_id: uuid.UUID) -> None:
    if str(a.id) in (r.imported or {}):
        raise DomainError("This file is already imported", "onboarding_template_imported", 409)
    if r.status not in WITH_SUPPORT:
        raise DomainError("This request is closed", "onboarding_template_status", 409)
    a.deleted_at = utcnow()
    audit(
        db,
        "onboarding.template_delete",
        user_id=user_id,
        plant_id=r.plant_id,
        entity_type="onboarding",
        entity_id=r.id,
        data={"file": a.filename},
    )


def mark_ready(db: Session, plant: Plant, r: OnboardingRequest, user_id: uuid.UUID) -> None:
    if r.status not in ("sent", "in_preparation"):
        raise DomainError("Only a request being prepared can be marked ready", "onboarding_ready", 409)
    if not files(db, r, TEMPLATE):
        raise DomainError("Upload the import files first", "onboarding_no_templates", 422)
    r.status, r.ready_at = "ready", utcnow()
    notify_permission(
        db,
        plant.id,
        "plant.admin",
        kind="onboarding",
        title=f"Import files ready: {r.number}",
        body="PlantPulse prepared your data. Open Data onboarding, check each file with Preview and import it.",
        link="/onboarding",
        dedupe_key=f"onboarding-ready:{r.id}:{r.ready_at:%Y%m%d%H%M%S}",
        email=True,
    )
    audit(db, "onboarding.ready", user_id=user_id, plant_id=plant.id, entity_type="onboarding", entity_id=r.id)


def check_can_import(r: OnboardingRequest, t: dict[str, Any]) -> None:
    if r.status != "ready":
        raise DomainError("PlantPulse has not marked the import files ready yet", "onboarding_template_status", 409)
    if t["imported"]:
        raise DomainError("This file is already imported", "onboarding_template_imported", 409)
    if not t["importable"]:
        raise DomainError("Import this file on its own page", "onboarding_template_own_page", 422)
    if t["waits_for"]:
        raise DomainError(f"Import these first: {', '.join(t['waits_for'])}", "onboarding_template_waits", 409)


def record_import(db: Session, r: OnboardingRequest, a: Attachment, kind: str, created: Any, user_id: uuid.UUID) -> None:
    done = dict(r.imported or {})
    done[str(a.id)] = {"kind": kind, "at": utcnow().isoformat(), "by": str(user_id), "created": created}
    r.imported = done
    audit(
        db,
        "onboarding.import",
        user_id=user_id,
        plant_id=r.plant_id,
        entity_type="onboarding",
        entity_id=r.id,
        data={"file": a.filename, "created": created},
    )
    importable = [t for t in templates(db, r) if t["importable"]]
    if importable and all(str(t["id"]) in done for t in importable):
        r.status, r.closed_at = "imported", utcnow()  # the 30 days before the files are deleted start now
        _end_support_if_idle(db, r.plant_id, user_id)
