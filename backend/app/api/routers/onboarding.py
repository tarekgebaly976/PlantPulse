import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Ctx, require
from app.core.db import get_db
from app.models.onboarding import OnboardingRequest
from app.services import onboarding as svc

router = APIRouter(prefix="/onboarding", tags=["data onboarding"])


class RequestIn(BaseModel):
    kinds: list[str] = Field(default_factory=list, max_length=len(svc.KINDS))
    note: str | None = Field(default=None, max_length=4000)


class RequestPatch(BaseModel):
    kinds: list[str] | None = Field(default=None, max_length=len(svc.KINDS))
    note: str | None = Field(default=None, max_length=4000)


@router.get("")
def list_requests(ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    rows = db.execute(
        select(OnboardingRequest).where(OnboardingRequest.plant_id == ctx.plant_id).order_by(OnboardingRequest.created_at.desc())
    ).scalars()
    return {
        "items": [svc.out(db, r) for r in rows],
        "kinds": list(svc.KINDS),
        "max_files": svc.MAX_FILES,
        "max_total_mb": svc.MAX_TOTAL_MB,
        "retention_days": svc.RETENTION_DAYS,
    }


@router.post("", status_code=201)
def create(body: RequestIn, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    return svc.out(db, svc.create(db, ctx.plant, body.kinds, body.note, ctx.user.id))


@router.get("/{rid}")
def one(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    return svc.out(db, svc.get(db, ctx.plant_id, rid))


@router.patch("/{rid}")
def update(
    rid: uuid.UUID, body: RequestPatch, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")
) -> dict:
    svc.enabled()
    r = svc.get(db, ctx.plant_id, rid)
    svc.update(db, r, body.kinds, body.note, ctx.user.id)
    return svc.out(db, r)


@router.post("/{rid}/send")
def send(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    r = svc.get(db, ctx.plant_id, rid)
    svc.send(db, ctx.plant, r, ctx.user.id, ctx.user.email)
    return svc.out(db, r)


@router.post("/{rid}/cancel")
def cancel(rid: uuid.UUID, ctx: Ctx = Depends(require("plant.admin")), db: Session = Depends(get_db, scope="function")) -> dict:
    svc.enabled()
    r = svc.get(db, ctx.plant_id, rid)
    svc.cancel(db, r, ctx.user.id)
    return svc.out(db, r)
