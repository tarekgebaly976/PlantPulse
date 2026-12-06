"""Arabic in the PDFs: the work order and KPI reports in the app's language, Arabic texts users typed, QR labels."""

import re
from types import SimpleNamespace

from app.services import labels, pdf_text, reports
from tests.conftest import mk_asset

AR_FONT = b"IBMPlexSansArabic"


def _fonts(pdf: bytes) -> set[bytes]:
    return set(re.findall(rb"/BaseFont /(?:[A-Z]{6}\+)?([A-Za-z-]+)", pdf))


def test_visual_order():
    # brackets keep their meaning in right-to-left text, dates and codes are never split at their dashes
    assert pdf_text.visual("أ (ب) ج", True) == pdf_text.shaped("ج (ب) أ")
    out = pdf_text.visual("أُنشئ في 2026-12-06 07:35", True)
    assert "2026-12-06 07:35" in out and "06-12-2026" not in out
    assert pdf_text.visual("WO-2026-00123 أمر العمل", True) == pdf_text.visual("أمر العمل", True) + " WO-2026-00123"
    assert pdf_text.visual("Plain English (no Arabic)") == "Plain English (no Arabic)"
    # an English name with brackets inside an Arabic line stays whole, and Arabic brackets around a Latin word pair up
    assert pdf_text.visual("Demo Plant (sample data) — أُنشئ", True).endswith(" — Demo Plant (sample data)")
    assert "(Alignment)" in pdf_text.visual("تمت المحاذاة (Alignment) بنجاح", True)
    # an English sentence with an Arabic name stays left to right
    assert pdf_text.visual("signed by: أحمد").startswith("signed by: ")


def test_wrap_keeps_reading_order():
    text = "تآكل في الرولمان مع نقص في الشحم وظهور صوت غير طبيعي عند السرعة الكاملة"
    lines = pdf_text.wrap(text, pdf_text.AR_FONT, 9, 120)
    assert len(lines) > 1 and " ".join(lines) == text


def test_work_order_pdf_in_arabic(world):
    planner = world.api("planner")
    line = mk_asset(planner, world, "MILL")
    wo = planner.ok(
        "post",
        "/work-orders",
        {"asset_id": line["id"], "type": "corrective", "title": "اهتزاز عالٍ في رولمان الطاحونة (الطرف الأمامي)"},
        status=201,
    )
    ar = planner.get(f"/reports/work-orders/{wo['id']}.pdf", headers={"X-Lang": "ar"})
    assert ar.status_code == 200 and ar.content[:5] == b"%PDF-"
    assert AR_FONT + b"-Bold" in _fonts(ar.content) and AR_FONT + b"-Regular" in _fonts(ar.content)
    # English report: Helvetica as before, the Arabic title in the Arabic font (it was not printable before)
    en = planner.get(f"/reports/work-orders/{wo['id']}.pdf")
    assert b"Helvetica-Bold" in _fonts(en.content) and AR_FONT + b"-Regular" in _fonts(en.content)
    plain = planner.ok("post", "/work-orders", {"asset_id": line["id"], "type": "corrective", "title": "plain"}, status=201)
    assert not any(f.startswith(AR_FONT) for f in _fonts(planner.get(f"/reports/work-orders/{plain['id']}.pdf").content))


def test_kpi_pdf_in_arabic(world):
    mgr = world.api("manager")
    ar = mgr.get("/reports/kpis.pdf", headers={"X-Lang": "ar"})
    assert ar.status_code == 200 and AR_FONT + b"-Bold" in _fonts(ar.content)
    assert not any(f.startswith(AR_FONT) for f in _fonts(mgr.get("/reports/kpis.pdf").content))


def test_labels_with_arabic_names():
    pdf = labels.sheet_pdf(
        [
            labels.Label("cmms:asset:a", "L2-MILL", "طاحونة الطحن الرئيسية للخط الثاني مع المحرك وصندوق التروس", "الخط الثاني › الطحن"),
            labels.Label("cmms:asset:b", "PUMP-1", "Feed pump", "Line 1"),
        ]
    )
    assert pdf[:5] == b"%PDF-" and AR_FONT + b"-Regular" in _fonts(pdf) and b"Helvetica-Bold" in _fonts(pdf)
    lines = labels._fit("طاحونة الطحن الرئيسية للخط الثاني مع المحرك وصندوق التروس والقاعدة الخرسانية", pdf_text.AR_FONT, 7.5, 40, 2)
    assert len(lines) == 2 and lines[-1].endswith("…")


def test_times_in_plant_time():
    plant = SimpleNamespace(timezone="Asia/Riyadh")
    assert reports._when("2026-12-06T08:10:05.173384+00:00", plant) == "2026-12-06 11:10"
    assert reports._when(None, plant) == "-"
