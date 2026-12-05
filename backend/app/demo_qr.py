"""Stable QR labels for the public demo.

The demo is put back to its sample data every night, and new_qr_token() is random, so a QR code printed from the demo
(a training slide, a printed label) would stop working the next morning. Here every asset and lubrication point of the
DEMO organization gets a token derived from its plant code and its own code instead: the same equipment has the same
QR code after every reset. Only the DEMO organization is touched; real plants keep their random tokens."""

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset
from app.models.lubrication import LubricationPoint
from app.models.tenancy import Organization, Plant


def stable_token(kind: str, plant_code: str, code: str) -> str:
    """24 hex characters, like new_qr_token(), so the app's scanners read it as any other label."""
    return hashlib.sha256(f"plantpulse-demo:{kind}:{plant_code}:{code}".encode()).hexdigest()[:24]


def stabilize_demo_qr(db: Session) -> int:
    """Give every asset and lubrication point of the DEMO organization its stable token. Returns how many changed."""
    org = db.execute(select(Organization).where(Organization.code == "DEMO")).scalar_one_or_none()
    if org is None:
        return 0
    n = 0
    for plant in db.execute(select(Plant).where(Plant.organization_id == org.id)).scalars():
        for model, kind in ((Asset, "asset"), (LubricationPoint, "lube")):
            for x in db.execute(select(model).where(model.plant_id == plant.id)).scalars():
                t = stable_token(kind, plant.code, x.code)
                if x.qr_token != t:
                    x.qr_token = t
                    n += 1
        db.flush()
    return n
