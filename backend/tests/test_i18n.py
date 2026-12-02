"""Server messages in the app's language (X-Lang): Arabic when asked, English otherwise; unknown text stays English."""

import uuid

from app.core.i18n import AR, tr
from tests.conftest import mk_asset
from tests.test_pm_import import HEADER, _xlsx

AR_HDR = {"X-Lang": "ar"}


def test_catalogue_matches_and_keeps_values():
    assert tr("asset 32-883 not found", "ar") == "لم يتم العثور على المعدة رقم 32-883."
    assert tr("Transition approved → closed is not allowed", "ar") == "لا يمكن نقل أمر العمل من الحالة معتمد إلى الحالة مغلق."
    assert tr("Ahmed Ali is on leave on 2026-12-05", "ar") == "أحمد علي في إجازة بتاريخ 2026-12-05.".replace("أحمد علي", "Ahmed Ali")
    assert tr("A cancellation reason is required", "ar") == "يرجى توضيح سبب الإلغاء."
    assert tr("Something not in the catalogue", "ar") == "Something not in the catalogue"
    assert tr("A cancellation reason is required", "en") == "A cancellation reason is required"
    assert len({en for en, _ in AR}) == len(AR)  # no template twice


def test_errors_and_import_checks_follow_the_app_language(world):
    api = world.api("planner")
    missing = f"/work-orders/{uuid.uuid4()}"
    assert api.get(missing).json()["detail"] == "Work order not found"
    assert api.get(missing, headers=AR_HDR).json()["detail"] == "لم يتم العثور على أمر العمل."
    line = mk_asset(api, world, "AR-LINE")
    mk_asset(api, world, "AR-DRYER", level="unit", parent=line["id"])
    bad = [HEADER, ["NOPE", "monthly", "x", "", "", "", "", "", ""], ["AR-DRYER", "sometimes", "y", "", "", "", "", "", ""]]
    p = api.post("/imports/pm_plans/preview", files=_xlsx(bad), headers=AR_HDR).json()
    msgs = {e["row"]: " ".join(e["errors"]) for e in p["errors"]}
    assert msgs[2] == "لم يتم العثور على المعدة رقم NOPE." and "التكرار (frequency)" in msgs[3]
    r = api.post("/imports/pm_plans/commit", files=_xlsx(bad), headers=AR_HDR)
    assert r.status_code == 422 and r.json()["detail"]["message"] == "الملف يحتوي على أخطاء، ولم يتم استيراد أي بيانات."


def test_texts_the_system_wrote_are_shown_in_the_app_language(world):
    api = world.api("planner")
    line = mk_asset(api, world, "AR-LINE2")
    mk_asset(api, world, "AR-PRESS", level="unit", parent=line["id"])
    api.ok("post", "/imports/pm_plans/commit", files=_xlsx([HEADER, ["AR-PRESS", "yearly", "Change bearings", "Mechanical", 60, 2, "yes", "", ""]]))
    jp = next(j for j in api.get("/pm/job-plans").json() if j["code"].startswith("AR-PRESS"))
    assert api.get(f"/pm/job-plans/{jp['id']}").json()["safety_precautions"] == "Machine shutdown required (offline task)."
    assert api.get(f"/pm/job-plans/{jp['id']}", headers=AR_HDR).json()["safety_precautions"] == "يتطلب تنفيذ هذه المهمة إيقاف الماكينة."
