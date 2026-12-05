"""The demo's QR codes are the same after every nightly reset: tokens come from the plant and equipment codes, so a QR
code on a training slide or a printed label keeps opening the same equipment. Real plants keep random tokens."""

from sqlalchemy import select

from app.core.db import SessionLocal
from app.demo_qr import stable_token
from app.models.assets import Asset
from app.models.lubrication import LubricationPoint
from app.models.tenancy import Organization, Plant
from app.seed import seed_demo
from tests.conftest import login

PW = "Demo-test-Pass-2026!"


def test_demo_qr_tokens_are_stable():
    seed_demo(PW, "general")  # nothing to do if an earlier test already made the demo
    with SessionLocal() as db:
        plant = db.execute(select(Plant).where(Plant.code == "DMO")).scalar_one()
        assets = db.execute(select(Asset).where(Asset.plant_id == plant.id)).scalars().all()
        points = db.execute(select(LubricationPoint).where(LubricationPoint.plant_id == plant.id)).scalars().all()
        assert assets and points
        assert all(a.qr_token == stable_token("asset", "DMO", a.code) for a in assets)
        assert all(p.qr_token == stable_token("lube", "DMO", p.code) for p in points)
        pid, a = plant.id, assets[0]
        code, token = a.code, a.qr_token
    assert len(token) == 24 and int(token, 16) >= 0  # hex, as the app's scanners expect
    tech = login("tech1@demo.example.com", pid, PW)
    assert tech.ok("get", f"/assets/by-qr/{token}")["code"] == code


def test_real_plants_keep_random_tokens():
    with SessionLocal() as db:
        q = select(Asset).join(Plant, Plant.id == Asset.plant_id).join(Organization, Organization.id == Plant.organization_id)
        other = db.execute(q.where(Organization.code != "DEMO").limit(50)).scalars().all()
        plants = {p.id: p.code for p in db.execute(select(Plant)).scalars()}
        assert all(a.qr_token != stable_token("asset", plants[a.plant_id], a.code) for a in other)
