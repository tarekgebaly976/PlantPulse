import hashlib
import io
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Ctx, get_ctx, require
from app.api.routers import io as io_router
from app.core.db import get_db
from app.core.errors import DomainError
from app.models.onboarding import OnboardingRequest
from app.models.system import Attachment
from app.services import imports as imp
from app.services import onboarding as svc
from app.services.common import utcnow
from app.services.storage import UploadRejected, get_storage, new_key, safe_filename, sniff

router = APIRouter(prefix="/onboarding", tags=["data onboarding"])


class RequestIn(BaseModel):
    kinds: list[str] = Field(default_factory=list, max_length=len(svc.KINDS))
    note: str | None = Field(default=None, max_length=4000)


class RequestPatch(BaseModel):
    kinds: list[str] | None = Field(default=None, max_length=len(svc.KINDS))
    note: str | None = Field(default=None, max_length=4000)


def staff(ctx: Ctx = Depends(get_ctx)) -> Ctx:
    """The plant's administrators, and PlantPulse support while it is let in."""
    if not (ctx.has("plant.admin") or ctx.has("onboarding.support")):
        raise HTTPException(403, "Missing permission: plant.admin")
    return ctx


def _req(db: Session, ctx: Ctx, rid: uuid.UUID) -> OnboardingRequest:
    svc.enabled()
    r = svc.get(db, ctx.plant_id, rid)
    if r.status not in svc.WITH_SUPPORT and not ctx.has("plant.admin"):  # support sees only what it works on
        raise DomainError("Request not found", "not_found", 404)
    return r


@router.get("")
def list_requests(ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    q = select(OnboardingRequest).where(OnboardingRequest.plant_id == ctx.plant_id).order_by(OnboardingRequest.created_at.desc())
    if not ctx.has("plant.admin"):
        q = q.where(OnboardingRequest.status.in_(svc.WITH_SUPPORT))
    return {
        "items": [svc.out(db, r) for r in db.execute(q).scalars()],
        "kinds": list(svc.KINDS),
        "max_files": svc.MAX_FILES,
        "max_total_mb": svc.MAX_TOTAL_MB,
        "retention_days": svc.RETENTION_DAYS,
        "support": svc.support_status(db, ctx.plant_id) | {"days": svc.SUPPORT_DAYS},
    }


@router.post("", status_code=201)
def create(body: RequestIn, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    return svc.out(db, svc.create(db, ctx.plant, body.kinds, body.note, ctx.user.id))


@router.get("/{rid}")
def one(rid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> dict:
    return svc.out(db, _req(db, ctx, rid))


@router.patch("/{rid}")
def update(
    rid: uuid.UUID, body: RequestPatch, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")
) -> dict:
    r = _req(db, ctx, rid)
    svc.update(db, r, body.kinds, body.note, ctx.user.id)
    return svc.out(db, r)


@router.post("/{rid}/send")
def send(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    r = _req(db, ctx, rid)
    svc.send(db, ctx.plant, r, ctx.user.id, ctx.user.email)
    return svc.out(db, r)


@router.post("/{rid}/cancel")
def cancel(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    r = _req(db, ctx, rid)
    svc.cancel(db, r, ctx.user.id)
    return svc.out(db, r)


# ---- PlantPulse support access (the plant's administrators decide)


@router.post("/{rid}/support")
def grant_support(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    return svc.grant_support(db, ctx.plant, _req(db, ctx, rid), ctx.user.id)


@router.delete("/support")
def end_support(ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    svc.end_support(db, ctx.plant_id, ctx.user.id)
    return svc.support_status(db, ctx.plant_id)


# ---- prepared import files


@router.post("/{rid}/templates", status_code=201)
def add_template(
    rid: uuid.UUID, file: UploadFile = File(...), ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")
) -> dict:
    r = _req(db, ctx, rid)
    content = file.file.read(10 * 1024 * 1024 + 1)
    svc.check_template_upload(db, r, len(content))
    name = safe_filename(file.filename or "file")
    try:
        ctype = sniff(name, content[:4096])
    except UploadRejected as e:
        raise HTTPException(415, str(e)) from e
    kind = svc.template_kind(name, content)
    key = new_key(ctx.plant_id, "." + name.rsplit(".", 1)[-1].lower())
    get_storage().put(key, io.BytesIO(content), ctype)
    a = Attachment(
        plant_id=ctx.plant_id,
        entity_type="onboarding",
        entity_id=r.id,
        category=svc.TEMPLATE,
        filename=name,
        content_type=ctype,
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        storage_key=key,
        uploaded_by_id=ctx.user.id,
        created_at=utcnow(),
    )
    db.add(a)
    db.flush()
    svc.template_added(db, r, a, ctx.user.id)
    return {"id": a.id, "kind": kind, "filename": name}


@router.delete("/{rid}/templates/{aid}", status_code=204)
def delete_template(rid: uuid.UUID, aid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> None:
    r = _req(db, ctx, rid)
    svc.delete_template(db, r, svc.template(db, r, aid), ctx.user.id)


@router.post("/{rid}/ready")
def ready(rid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> dict:
    r = _req(db, ctx, rid)
    svc.mark_ready(db, ctx.plant, r, ctx.user.id)
    return svc.out(db, r)


def _rows(a: Attachment) -> list[dict]:
    try:
        return imp.read_rows(a.filename, svc.read_template(a))
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    except Exception as e:  # noqa: BLE001 - malformed spreadsheets
        raise HTTPException(422, f"Could not read file: {type(e).__name__}") from e


def _check(kind: str, db: Session, ctx: Ctx, rows: list[dict]) -> tuple[dict, dict]:
    """The app's own import checks (no permission needed: nothing is written). Returns (validation, summary)."""
    if kind == "assets":
        v = imp.validate_assets(db, ctx.plant, rows)
        return v, io_router._strip(v)
    if kind == "parts":
        v = imp.validate_parts(db, ctx.plant, rows)
        return v, io_router._strip(v)
    validate, _, summary, _ = io_router.PLAN_IMPORTS[kind]
    v = io_router._validate(kind, validate, db, ctx, rows)
    return v, summary(v)


def _template(db: Session, ctx: Ctx, rid: uuid.UUID, aid: uuid.UUID) -> tuple[OnboardingRequest, Attachment, dict]:
    r = _req(db, ctx, rid)
    a = svc.template(db, r, aid)
    t = next(x for x in svc.templates(db, r) if x["id"] == a.id)
    if not t["importable"]:
        raise DomainError("Import this file on its own page", "onboarding_template_own_page", 422)
    return r, a, t


@router.post("/{rid}/templates/{aid}/preview")
def preview(rid: uuid.UUID, aid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> dict:
    _, a, t = _template(db, ctx, rid, aid)
    rows = _rows(a)
    sp = db.begin_nested()
    try:
        return _check(t["kind"], db, ctx, rows)[1]
    finally:
        sp.rollback()


@router.post("/{rid}/templates/{aid}/errors.csv")
def errors_csv(rid: uuid.UUID, aid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> Response:
    _, a, t = _template(db, ctx, rid, aid)
    rows = _rows(a)
    sp = db.begin_nested()
    try:
        v = _check(t["kind"], db, ctx, rows)[0]
    finally:
        sp.rollback()
    return Response(
        imp.errors_csv(v["errors"]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{t["kind"]}_import_errors.csv"'},
    )


@router.post("/{rid}/templates/{aid}/import")
def import_template(rid: uuid.UUID, aid: uuid.UUID, ctx: Ctx = Depends(staff), db: Session = Depends(get_db, scope="function")) -> dict:
    """The plant imports a prepared file with the same rights and checks as on the import page (support cannot)."""
    r, a, t = _template(db, ctx, rid, aid)
    svc.check_can_import(r, t)
    kind = t["kind"]
    ctx.require({"assets": "asset.import", "parts": "inventory.manage"}.get(kind) or io_router.PLAN_IMPORTS[kind][3])
    rows = _rows(a)
    v, summary = _check(kind, db, ctx, rows)
    if v["invalid"]:
        raise HTTPException(422, {"message": "Import has validation errors; nothing was imported", **summary})
    try:
        if kind == "assets":
            created = imp.commit_assets(db, ctx.plant, rows, ctx.user.id)
        elif kind == "parts":
            created = imp.commit_parts(db, ctx.plant, rows, ctx.user.id)
        else:
            commit = io_router.PLAN_IMPORTS[kind][1]
            if kind in io_router.CTX_IMPORTS:
                created = commit(db, ctx.plant, rows, ctx.user.id, ctx)  # type: ignore[call-arg]
            else:
                created = commit(db, ctx.plant, rows, ctx.user.id)
    except ValueError as e:
        raise HTTPException(422, {"message": str(e), **summary}) from e
    svc.record_import(db, r, a, kind, created, ctx.user.id)
    return {"created": created} | svc.out(db, r)
