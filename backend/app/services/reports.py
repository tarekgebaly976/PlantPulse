import io
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.i18n import tr
from app.core.kpi_definitions import KPI_DEFINITIONS
from app.models.tenancy import Plant
from app.services import kpi as kpisvc
from app.services import pdf_text

# Fixed words of the PDFs in Arabic (Modern Standard Arabic, the app's own words where the app has them).
AR_WORDS = {
    "Work Order": "أمر العمل",
    "generated": "أُنشئ في",
    "Field": "البند",
    "Value": "القيمة",
    "Title": "العنوان",
    "Type / Priority": "النوع / الأولوية",
    "Status": "الحالة",
    "Asset": "المعدة",
    "Due": "تاريخ الاستحقاق",
    "Planned": "المخطط",
    "Actual": "الفعلي",
    "Safety": "السلامة",
    "Testing": "الاختبار",
    "Findings": "الملاحظات",
    "Root cause": "السبب الجذري",
    "Corrective action": "الإجراء التصحيحي",
    "Cost": "التكلفة",
    "Checklist": "قائمة الفحص",
    "Task": "المهمة",
    "Done": "تم",
    "OK": "سليم",
    "Reading": "القراءة",
    "Labor": "العمالة",
    "Date": "التاريخ",
    "Technician": "الفني",
    "Hours": "الساعات",
    "Materials": "المواد وقطع الغيار",
    "Part": "قطعة الغيار",
    "Type": "النوع",
    "Qty": "الكمية",
    "Unit cost": "تكلفة الوحدة",
    "Total": "الإجمالي",
    "Approval history": "سجل الاعتمادات",
    "When": "الوقت",
    "From": "من",
    "To": "إلى",
    "By": "بواسطة",
    "Comment": "تعليق",
    "Maintenance KPI report": "تقرير مؤشرات أداء الصيانة",
    "KPI": "المؤشر",
    "n/a": "غير متاح",
    "Yes": "نعم",
    "No": "لا",
    "signed by": "وقّع",
    "equipment on this route": "عدد المعدات في هذا المسار",
    "Permit": "تصريح العمل",
    "required": "مطلوب",
    "passed": "ناجح",
}
# The app's words for work order types and statuses (frontend/src/lib/locales/ar.ts) and stock movements.
AR_VALUES = {
    "preventive": "وقائية",
    "predictive": "تنبؤية",
    "corrective": "تصحيحية",
    "emergency": "عطل طارئ",
    "inspection": "فحص",
    "improvement": "تحسين",
    "shutdown": "توقف مخطط",
    "lubrication": "تزييت",
    "triage": "فرز",
    "awaiting_approval": "بانتظار الاعتماد",
    "approved": "معتمد",
    "planned": "مخطط",
    "scheduled": "مجدول",
    "in_progress": "قيد التنفيذ",
    "on_hold": "معلق",
    "awaiting_review": "بانتظار المراجعة / الاختبار",
    "completed": "مكتمل",
    "closed": "مغلق فنيًا",
    "cancelled": "ملغى",
    "receipt": "استلام",
    "issue": "صرف",
    "return": "إرجاع",
    "adjustment": "تسوية",
    "transfer_out": "تحويل صادر",
    "transfer_in": "تحويل وارد",
}
AR_KPI = {
    "pm_compliance": "الالتزام بالصيانة الوقائية",
    "schedule_compliance": "الالتزام بالجدول",
    "planned_maintenance_pct": "نسبة الصيانة المخططة",
    "backlog": "الأعمال المتراكمة",
    "overdue_work_orders": "أوامر العمل المتأخرة",
    "emergency_pct": "نسبة الأعطال الطارئة",
    "mtbf": "متوسط الوقت بين الأعطال (MTBF)",
    "mttr": "متوسط وقت الإصلاح (MTTR)",
    "availability": "الإتاحية",
    "oee": "الفعالية الكلية للمعدات (OEE)",
    "cost_per_ton": "تكلفة الصيانة لكل طن",
    "cost_by_department": "التكلفة حسب القسم",
    "repeat_failure_rate": "معدل تكرار الأعطال",
    "breakdown_downtime": "وقت التوقف بسبب الأعطال",
    "lubrication_compliance": "الالتزام بالتزييت",
    "pdm_alerts": "تنبيهات مراقبة الحالة",
    "stockout_rate": "معدل نفاد المخزون",
    "labor_utilization": "استغلال العمالة",
    "budget_vs_actual": "الموازنة مقابل الفعلي",
    "shutdown_progress": "تقدم التوقف المخطط",
}
AR_UNITS = {"h": "ساعة", "count": "عدد"}
FRAME_W = 180 * mm  # A4 minus 15 mm margins
TEXT_W = FRAME_W - 12  # inside the frame's own 6 pt padding on each side


class _Doc:
    """Words, values and paragraph styles of one PDF in the app's language."""

    def __init__(self, lang: str):
        self.lang = "ar" if lang == "ar" else "en"
        self.st = pdf_text.Styles(self.lang)

    def w(self, en: str) -> str:
        return AR_WORDS.get(en, en) if self.lang == "ar" else en

    def v(self, value: object) -> str:
        """A value as shown: Yes/No for flags, the app's words for statuses and types, "-" for empty."""
        if value is None or value == "":
            return "-"
        if isinstance(value, bool):
            return self.w("Yes" if value else "No")
        s = str(value)
        return AR_VALUES.get(s, s) if self.lang == "ar" else s

    def table(self, rows: list[list], widths: list[float] | None = None) -> Table:
        widths = widths or [FRAME_W / len(rows[0])] * len(rows[0])
        cells = [
            [self.st.p(c, wd - 12, self.st.head if i == 0 else None) for c, wd in zip(r, widths, strict=True)] for i, r in enumerate(rows)
        ]
        if self.lang == "ar":  # the first column on the right
            cells, widths = [r[::-1] for r in cells], widths[::-1]
        t = Table(cells, colWidths=widths, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b57")),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return t

    def heading(self, en: str) -> list:
        return [Spacer(1, 8), self.st.p(self.w(en), TEXT_W, self.st.h2)]


def work_order_pdf(plant: Plant, d: dict, lang: str = "en") -> bytes:
    """In the app's language; texts the users wrote (title, findings, names) as they wrote them, Arabic included."""
    x = _Doc(lang)
    w, v = x.w, x.v
    wo = d["work_order"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, title=wo["number"])
    el = [
        x.st.p(f"{w('Work Order')} {wo['number']}", TEXT_W, x.st.title),
        x.st.p(f"{plant.name} — {w('generated')} {_when(datetime.now(UTC), plant)}", TEXT_W),
        Spacer(1, 6),
    ]
    a = d.get("asset") or {}
    asset = f"{a.get('code') or ''} {a.get('name') or ''}".strip()
    if (d.get("route_assets") or 0) > 1:  # a lubrication route: the asset is only the first of its equipment
        asset += f" · {w('equipment on this route')}: {d['route_assets']}"
    permit = f"{w('Permit')}: {v(wo['requires_permit'])}" + (f" ({wo['permit_reference']})" if wo["permit_reference"] else "")
    el.append(
        x.table(
            [
                [w("Field"), w("Value")],
                [w("Title"), wo["title"]],
                [w("Type / Priority"), f"{v(wo['type'])} / {wo['priority']}"],
                [w("Status"), v(wo["status"])],
                [w("Asset"), asset],
                [w("Due"), v(wo["due_date"])],
                [w("Planned"), f"{v(wo['planned_start'])} → {v(wo['planned_end'])}"],
                [w("Actual"), f"{v(wo['actual_start'])} → {v(wo['actual_end'])}"],
                [w("Safety"), f"LOTO: {v(wo['requires_loto'])} · {permit} · {w('signed by')}: {d.get('safety_signed_by') or '-'}"],
                [
                    w("Testing"),
                    f"{w('required')}: {v(wo['requires_testing'])} · {w('passed')}: {v(wo['test_passed'])} {wo['test_result'] or ''}".strip(),
                ],
                [w("Findings"), v(wo["findings"])],
                [w("Root cause"), v(wo["root_cause"])],
                [w("Corrective action"), v(wo["corrective_action"])],
                [w("Cost"), _cost(wo, x.lang)],
            ],
            [45 * mm, 135 * mm],
        )
    )
    if d["checklist"]:
        el += x.heading("Checklist") + [
            x.table(
                [["#", w("Task"), w("Done"), w("OK"), w("Reading")]]
                + [[c["seq"], c["description"], v(c["is_done"]), v(c["is_ok"]), v(c["reading_value"])] for c in d["checklist"]],
                [10 * mm, 100 * mm, 20 * mm, 20 * mm, 30 * mm],
            )
        ]
    if d["labor"]:
        el += x.heading("Labor") + [
            x.table(
                [[w("Date"), w("Technician"), w("Hours"), w("Cost")]]
                + [[r["work_date"], r["name"], r["hours"], r["cost"]] for r in d["labor"]]
            )
        ]
    if d["transactions"]:
        el += x.heading("Materials") + [
            x.table(
                [[w("Part"), w("Type"), w("Qty"), w("Unit cost"), w("Total")]]
                + [[t["part_code"], v(t["type"]), t["quantity"], t["unit_cost"], t["total_cost"]] for t in d["transactions"]]
            )
        ]
    el += x.heading("Approval history") + [
        x.table(
            [[w("When"), w("From"), w("To"), w("By"), w("Comment")]]
            + [[_when(h["at"], plant), v(h["from"]), v(h["to"]), v(h["by"]), v(h["comment"])] for h in d["history"]]
        )
    ]
    doc.build(el)
    return buf.getvalue()


def _when(at: object, plant: Plant) -> str:
    """A moment as the plant reads it: its own time zone, to the minute."""
    if isinstance(at, str):
        try:
            at = datetime.fromisoformat(at)
        except ValueError:
            return at
    if not isinstance(at, datetime):
        return "-" if at is None else str(at)
    if at.tzinfo is not None:
        try:
            at = at.astimezone(ZoneInfo(plant.timezone or "UTC"))
        except (ZoneInfoNotFoundError, ValueError):
            pass
    return f"{at:%Y-%m-%d %H:%M}"


def _cost(wo: dict, lang: str) -> str:
    """In Arabic the total gets its own words: "… = 4600 SAR" next to Arabic words would be drawn in a mixed order."""
    la, ma, se, total, cur = (
        wo[k] for k in ("actual_labor_cost", "actual_material_cost", "actual_service_cost", "actual_cost", "currency")
    )
    if lang == "ar":
        return f"العمالة {la} + المواد {ma} + الخدمات {se}، والإجمالي {total} {cur}"
    return f"labor {la} + material {ma} + services {se} = {total} {cur}"


def _fmt(k: dict, x: _Doc) -> str:
    if not k["available"]:
        return f"{x.w('n/a')} — {tr(k['reason'] or '', x.lang)}"
    unit = AR_UNITS.get(k["unit"], k["unit"]) if x.lang == "ar" else k["unit"]
    return f"{k['value']} {unit}"


def kpi_pdf(db: Session, s: kpisvc.Scope, lang: str = "en") -> bytes:
    x = _Doc(lang)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, title=x.w("Maintenance KPI report"))
    names = {d["code"]: (AR_KPI.get(d["code"], d["name"]) if x.lang == "ar" else d["name"]) for d in KPI_DEFINITIONS}
    rows = [[x.w("KPI"), x.w("Value")]] + [[names.get(k["code"], k["code"]), _fmt(k, x)] for k in kpisvc.compute_all(db, s)]
    note = (
        f"{s.plant.name} — الفترة من {s.start} إلى {s.end}. تُحسب القيم من البيانات المسجلة فقط، ويظهر سبب عدم توفر أي مؤشر غير متاح."
        if x.lang == "ar"
        else f"{s.plant.name} — period {s.start} to {s.end}. Values are computed from recorded data only; unavailable KPIs show the reason."
    )
    doc.build(
        [
            x.st.p(x.w("Maintenance KPI report"), TEXT_W, x.st.title),
            x.st.p(note, TEXT_W),
            Spacer(1, 6),
            x.table(rows, [70 * mm, 110 * mm]),
        ]
    )
    return buf.getvalue()


def kpi_xlsx(db: Session, s: kpisvc.Scope) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "KPIs"
    ws.append(["Plant", s.plant.name, "Period", str(s.start), str(s.end)])
    ws.append(["code", "name", "value", "unit", "available", "reason", "numerator", "denominator", "formula"])
    defs = {d["code"]: d for d in KPI_DEFINITIONS}
    for k in kpisvc.compute_all(db, s):
        d = defs.get(k["code"], {})
        ws.append(
            [
                k["code"],
                d.get("name"),
                k["value"],
                k["unit"],
                k["available"],
                k["reason"],
                k["numerator"],
                k["denominator"],
                d.get("formula"),
            ]
        )
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()
