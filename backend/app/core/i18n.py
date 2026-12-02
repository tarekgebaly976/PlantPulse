"""Server messages in the user's language (Arabic first; English stays the source and the fallback).

The app sends its interface language in the X-Lang header. Error messages, import checks and texts the system writes
are translated here, at one point on the way out, from a catalogue of English templates: `{name}` in a template takes
any text (numbers, codes, names), which is carried over unchanged. A message without a translation stays in English,
so nothing breaks when a new message is added before its translation.

Style (agreed 2 Dec 2026): Modern Standard Arabic, polite and complete sentences ("يرجى …", "لم يتم العثور على …").
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

# (English template, Arabic template). Most specific first where two templates could match the same text.
AR: list[tuple[str, str]] = [
    # ---------------------------------------------------------------- access and session
    ("Your access is limited to your department", "صلاحيتك تقتصر على قسمك فقط."),
    ("Missing permission: {perm}", "ليست لديك صلاحية لتنفيذ هذا الإجراء ({perm})."),
    ("Not authenticated", "يرجى تسجيل الدخول."),
    ("Session expired", "انتهت الجلسة. يرجى تسجيل الدخول مرة أخرى."),
    ("Account disabled", "هذا الحساب موقوف. يرجى التواصل مع مسؤول النظام."),
    ("CSRF token missing or invalid", "انتهت صلاحية الصفحة. يرجى تحديثها والمحاولة مرة أخرى."),
    ("No access to this plant", "ليست لديك صلاحية على هذا المصنع."),
    ("Rate limit exceeded", "عدد كبير من الطلبات في وقت قصير. يرجى الانتظار قليلاً ثم المحاولة مرة أخرى."),
    ("Internal server error", "حدث خطأ غير متوقع. يرجى المحاولة مرة أخرى."),
    ("Record was modified concurrently; reload and retry", "تم تعديل هذا السجل من مستخدم آخر. يرجى تحديث الصفحة والمحاولة مرة أخرى."),
    ("Conflicts with existing data (duplicate or invalid reference)", "يتعارض مع بيانات موجودة (تكرار أو مرجع غير صحيح)."),
    (
        "This work order was changed by someone else. Reload and retry.",
        "تم تعديل أمر العمل من مستخدم آخر. يرجى تحديث الصفحة والمحاولة مرة أخرى.",
    ),
    # ---------------------------------------------------------------- not found
    ("Work order not found", "لم يتم العثور على أمر العمل."),
    ("Request not found", "لم يتم العثور على طلب العمل."),
    ("Asset not found in this plant", "لم يتم العثور على المعدة في هذا المصنع."),
    ("Asset not found", "لم يتم العثور على المعدة."),
    ("Asset is not in this plant", "المعدة ليست في هذا المصنع."),
    ("Schedule not found", "لم يتم العثور على الجدول."),
    ("Department not found", "لم يتم العثور على القسم."),
    ("Placement not found", "لم يتم العثور على هذا التكليف."),
    ("Stop window not found", "لم يتم العثور على فترة التوقف."),
    ("Isolation point not found", "لم يتم العثور على نقطة العزل."),
    ("Checklist item not found", "لم يتم العثور على بند قائمة الفحص."),
    ("Part or warehouse not found", "لم يتم العثور على قطعة الغيار أو المخزن."),
    ("Part not found", "لم يتم العثور على قطعة الغيار."),
    ("Supplier not found", "لم يتم العثور على المورد."),
    ("Record not found", "لم يتم العثور على السجل."),
    ("Reservation not found", "لم يتم العثور على الحجز."),
    ("Shutdown package not found", "لم يتم العثور على حزمة التوقف."),
    # ---------------------------------------------------------------- work requests
    ("Request already triaged", "تمت مراجعة هذا الطلب من قبل."),
    ("A reason is required to reject a request", "يرجى توضيح سبب رفض الطلب."),
    ("This reference belongs to another request", "هذا المرجع مستخدم في طلب آخر."),
    # ---------------------------------------------------------------- work orders: status and safety
    ("Transition {frm} → {to} is not allowed", "لا يمكن نقل أمر العمل من الحالة {frm} إلى الحالة {to}."),
    ("Only emergency breakdowns may bypass approval", "الأعطال الطارئة فقط يمكن أن تتجاوز الاعتماد."),
    ("Planned start date is required to schedule", "يرجى تحديد تاريخ البدء المخطط قبل الجدولة."),
    ("LOTO / permit sign-off is required before work starts", "يلزم اعتماد العزل وتصريح العمل قبل بدء العمل."),
    ("The permit has expired; renew it before work restarts", "انتهت صلاحية تصريح العمل. يرجى تجديده قبل استئناف العمل."),
    ("The permit has expired", "انتهت صلاحية تصريح العمل."),
    ("Permit reference is required for sign-off", "يرجى إدخال رقم تصريح العمل قبل الاعتماد."),
    ("Permit reference is required", "يرجى إدخال رقم تصريح العمل."),
    (
        "Record at least one LOTO isolation point (lock applied) before sign-off",
        "يرجى تسجيل نقطة عزل واحدة على الأقل (مع تركيب القفل) قبل الاعتماد.",
    ),
    ("Zero energy must be verified on every isolation point", "يجب التحقق من انعدام الطاقة عند كل نقطة عزل."),
    ("Remove all LOTO locks (isolation register) before completing the work", "يرجى فك جميع أقفال العزل (سجل العزل) قبل إنهاء العمل."),
    ("Safety (LOTO/permit) sign-off is required", "يلزم اعتماد السلامة (العزل وتصريح العمل)."),
    ("A passed test / inspection result is required", "يلزم تسجيل نتيجة اختبار أو فحص ناجحة."),
    ("{n} required checklist item(s) not completed", "لم يتم إكمال {n} من بنود قائمة الفحص الإلزامية."),
    (
        "Problem, cause and remedy codes are required for this work order type",
        "يلزم إدخال رموز المشكلة والسبب والإصلاح لهذا النوع من أوامر العمل.",
    ),
    ("Root cause is required for emergency breakdowns", "يلزم تحديد السبب الجذري للأعطال الطارئة."),
    ("already completed: close it instead", "تم إنهاء أمر العمل بالفعل. يرجى إغلاقه بدلاً من ذلك."),
    ("already {status}", "أمر العمل في الحالة {status} بالفعل."),
    ("A cancellation reason is required", "يرجى توضيح سبب الإلغاء."),
    ("Closed or cancelled work orders are read-only", "أوامر العمل المغلقة أو الملغاة للعرض فقط."),
    ("Completed work orders accept execution details only", "أوامر العمل المنتهية تقبل تفاصيل التنفيذ فقط."),
    ("planned_end must be after planned_start", "يجب أن يكون تاريخ الانتهاء المخطط بعد تاريخ البدء المخطط."),
    ("Unknown permit type: {types}", "نوع تصريح غير معروف: {types}."),
    ("Invalid {kind} code", "رمز {kind} غير صحيح."),
    ("This reference belongs to another work order", "هذا المرجع مستخدم في أمر عمل آخر."),
    ("Invalid ids", "معرّفات غير صحيحة."),
    # ---------------------------------------------------------------- work orders: people and execution
    ("Cannot assign a finished work order", "لا يمكن تكليف أمر عمل منتهٍ."),
    ("Assignee is not an active member of this plant", "الشخص المكلّف ليس مستخدماً نشطاً في هذا المصنع."),
    ("User is not a member of this plant", "المستخدم ليس عضواً في هذا المصنع."),
    ("Supervisor is not a member of this plant", "المشرف ليس عضواً في هذا المصنع."),
    ("{name} is on leave on {day}", "{name} في إجازة بتاريخ {day}."),
    ("{name} is on {kind} on {day}", "{name} غير متاح ({kind}) بتاريخ {day}."),
    ("Assignment conflicts: {list} (resubmit with force=true to override)", "تعارضات في التكليف: {list}. يمكنك التأكيد للتكليف رغم ذلك."),
    ("Labor can only be recorded on active work orders", "يمكن تسجيل ساعات العمل على أوامر العمل النشطة فقط."),
    ("You can only record your own labor", "يمكنك تسجيل ساعات عملك فقط."),
    ("Labor cannot be booked in the future", "لا يمكن تسجيل ساعات عمل بتاريخ مستقبلي."),
    ("Only assigned technicians or editors may update this work order", "يمكن تعديل أمر العمل من الفنيين المكلّفين أو المخوّلين فقط."),
    ("You are not assigned to this work order", "أنت غير مكلّف بأمر العمل هذا."),
    ("Only assigned technicians or supervisors may record execution", "يمكن تسجيل التنفيذ من الفنيين المكلّفين أو المشرفين فقط."),
    ("Work must be in progress to record execution", "يجب أن يكون العمل قيد التنفيذ لتسجيل التنفيذ."),
    ("Cannot add locks to a finished work order", "لا يمكن إضافة أقفال إلى أمر عمل منتهٍ."),
    ("energy_type must be one of: {list}", "نوع الطاقة يجب أن يكون أحد الأنواع التالية: {list}."),
    ("Test results are recorded during execution or review", "تُسجَّل نتائج الاختبار أثناء التنفيذ أو المراجعة."),
    ("A reading value is required", "يرجى إدخال قيمة القراءة."),
    # ---------------------------------------------------------------- weekly maintenance schedule
    ("A plan is 1 to {n} days long", "مدة الخطة من يوم واحد إلى {n} يوماً."),
    ("Choose one of your departments to plan", "يرجى اختيار أحد أقسامك للتخطيط."),
    ("Not your department", "هذا القسم ليس من أقسامك."),
    ("This plan is approved; reopen it to propose again", "تم اعتماد هذه الخطة. يرجى إعادة فتحها لإعداد مقترح جديد."),
    ("Overlaps the plan of {start} – {end}", "تتداخل مع خطة الفترة {start} – {end}."),
    ("This week is approved; reopen it to change it", "تم اعتماد هذا الأسبوع. يرجى إعادة فتحه لإجراء أي تعديلات."),
    ("This week is approved; reopen it instead", "تم اعتماد هذا الأسبوع. يرجى إعادة فتحه."),
    ("Only a proposed draft can be approved by the engineer", "يعتمد المهندس المسودة المقترحة فقط."),
    ("The week is already a draft", "الأسبوع في حالة مسودة بالفعل."),
    ("Not allowed to send this week back", "ليست لديك صلاحية لإعادة هذا الأسبوع."),
    ("The engineer approves the week first", "يجب على المهندس اعتماد الأسبوع أولاً."),
    ("Only an approved week can be reopened", "يمكن إعادة فتح الأسبوع المعتمد فقط."),
    ("The whole plant's plan is changed by someone who plans the whole plant", "يعدّل خطة المصنع بالكامل من يخطط للمصنع بالكامل فقط."),
    ("The day is not in this plan", "هذا اليوم ليس ضمن الخطة."),
    ("This person is already on that work order", "هذا الشخص مكلّف بأمر العمل بالفعل."),
    ("Work order is not in this week", "أمر العمل ليس ضمن هذا الأسبوع."),
    ("This work order is not open for scheduling this week", "أمر العمل غير متاح للجدولة في هذا الأسبوع."),
    ("Enter the estimated hours of the work order first", "يرجى إدخال الساعات المقدّرة لأمر العمل أولاً."),
    ("Deferred in the weekly schedule: {reason}", "تم تأجيل المهمة في الجدول الأسبوعي: {reason}"),
    # ---------------------------------------------------------------- texts the system writes
    ("Machine shutdown required (offline task).", "يتطلب تنفيذ هذه المهمة إيقاف الماكينة."),
    ("PM cancelled: {reason}", "تم إلغاء الصيانة الوقائية: {reason}"),
    (
        "{n} lubrication point(s). Use only the specified lubricant or an approved alternative.",
        "{n} من نقاط التزييت. يُستخدم مادة التزييت المحددة أو بديل معتمد فقط.",
    ),
    # ---------------------------------------------------------------- imports (preview checks)
    ("Import has validation errors; nothing was imported", "الملف يحتوي على أخطاء، ولم يتم استيراد أي بيانات."),
    ("Import file too large (max 10 MB)", "حجم الملف كبير جداً (الحد الأقصى 10 ميجابايت)."),
    ("Could not read file: {err}", "تعذّرت قراءة الملف ({err})."),
    ("Unknown template", "قالب غير معروف."),
    ("Unknown import", "نوع استيراد غير معروف."),
    ("Unsupported format", "صيغة الملف غير مدعومة."),
    ("Replace is only available for PM, PdM and lubrication plans", "الاستبدال متاح لخطط الصيانة الوقائية والتنبؤية والتزييت فقط."),
    ("{field} must be ≥ 0", "يجب أن تكون قيمة {field} صفراً أو أكثر."),
    ("{field} is not a number", "قيمة {field} ليست رقماً."),
    ("{field} must be YYYY-MM-DD", "يجب كتابة {field} بالصيغة YYYY-MM-DD."),
    ("code is required", "الرمز (code) مطلوب."),
    ("name is required", "الاسم (name) مطلوب."),
    ("description is required", "الوصف (description) مطلوب."),
    ("duplicate code in file (also row {row})", "الرمز مكرر في الملف (موجود أيضاً في السطر {row})."),
    ("duplicate: code already exists in this plant", "الرمز موجود بالفعل في هذا المصنع."),
    ("duplicate: code already exists", "الرمز موجود بالفعل."),
    ("unknown department_code", "رمز القسم (department_code) غير معروف."),
    ("invalid level", "المستوى (level) غير صحيح."),
    ("criticality must be A, B or C", "درجة الأهمية (criticality) يجب أن تكون A أو B أو C."),
    ("parent_code required for levels below production_line", "يلزم إدخال المعدة الأم (parent_code) للمستويات أسفل خط الإنتاج."),
    ("{child} cannot be under {parent}", "لا يمكن أن يكون المستوى {child} تحت المستوى {parent}."),
    ("min_qty exceeds max_qty", "الحد الأدنى (min_qty) أكبر من الحد الأقصى (max_qty)."),
    ("qty_on_hand cannot be negative", "الكمية المتوفرة (qty_on_hand) لا يمكن أن تكون سالبة."),
    ("warehouse is required for qty_on_hand (more than one store)", "يلزم تحديد المخزن مع الكمية المتوفرة (يوجد أكثر من مخزن)."),
    ("asset_code is required", "رمز المعدة (asset_code) مطلوب."),
    ("asset {code} not found", "لم يتم العثور على المعدة رقم {code}."),
    ("task is required", "وصف المهمة (task) مطلوب."),
    (
        "frequency must be weekly/monthly/quarterly/semiannual/yearly or a number of days",
        "التكرار (frequency) يجب أن يكون weekly أو monthly أو quarterly أو semiannual أو yearly أو عدداً من الأيام.",
    ),
    ("priority must be P1, P2, P3 or P4", "الأولوية (priority) يجب أن تكون P1 أو P2 أو P3 أو P4."),
    ("unknown permit type: {types}", "نوع تصريح غير معروف: {types}."),
    ("lubricant_code is required", "رمز مادة التزييت (lubricant_code) مطلوب."),
    ("lubricant {code} is new: lubricant_name is required", "مادة التزييت {code} جديدة: يلزم إدخال اسمها (lubricant_name)."),
    ("lubricant_type must be grease or oil", "نوع مادة التزييت (lubricant_type) يجب أن يكون grease أو oil."),
    ("quantity must be > 0", "الكمية (quantity) يجب أن تكون أكبر من صفر."),
    ("point_code longer than 40 characters", "رمز النقطة (point_code) أطول من 40 حرفاً."),
    ("lubrication point {code} already exists (imported before?)", "نقطة التزييت {code} موجودة بالفعل (ربما تم استيرادها من قبل)."),
    ("duplicate point_code in file (also row {row})", "رمز النقطة مكرر في الملف (موجود أيضاً في السطر {row})."),
    ("point_name is required", "اسم نقطة القياس (point_name) مطلوب."),
    ("technique must be one of: {list}", "طريقة القياس (technique) يجب أن تكون إحدى القيم التالية: {list}."),
    ("unit is required", "الوحدة (unit) مطلوبة."),
    (
        "priority must be critical, high or normal (or 1, 2, 3)",
        "الأولوية (priority) يجب أن تكون critical أو high أو normal (أو 1 أو 2 أو 3).",
    ),
    ("measurement point {code} already exists (imported before?)", "نقطة القياس {code} موجودة بالفعل (ربما تم استيرادها من قبل)."),
]
CATALOGUES = {"ar": AR}


@lru_cache(maxsize=4)
def _compiled(lang: str) -> tuple[dict[str, str], list[tuple[re.Pattern[str], str]]]:
    exact: dict[str, str] = {}
    patterns: list[tuple[re.Pattern[str], str, int]] = []
    for en, tr in CATALOGUES.get(lang, []):
        if "{" not in en:
            exact[en] = tr
            continue
        rx = "".join(f"(?P<{p[1:-1]}>.+?)" if p.startswith("{") else re.escape(p) for p in re.split(r"(\{\w+\})", en) if p)
        patterns.append((re.compile(f"^{rx}$", re.S), tr, len(re.sub(r"\{\w+\}", "", en))))
    # The template with the most fixed words wins ("asset {code} not found" before "{what} not found").
    patterns.sort(key=lambda p: -p[2])
    return exact, [(rx, tr) for rx, tr, _ in patterns]


def lang_of(header: str | None) -> str:
    """The interface language sent by the app (X-Lang), reduced to a supported catalogue or "en"."""
    lang = (header or "").strip().lower()[:2]
    return lang if lang in CATALOGUES else "en"


# Values carried into a message that the app shows in its own words (work order statuses).
WORDS = {
    "ar": {
        "triage": "فرز",
        "awaiting_approval": "بانتظار الاعتماد",
        "approved": "معتمد",
        "planned": "مخطط",
        "scheduled": "مجدول",
        "in_progress": "قيد التنفيذ",
        "on_hold": "معلق",
        "awaiting_review": "بانتظار المراجعة / الاختبار",
        "completed": "مكتمل",
        "closed": "مغلق",
        "cancelled": "ملغى",
        "leave": "إجازة",
        "training": "تدريب",
    }
}


def tr(text: str, lang: str) -> str:
    """One message in `lang`; several joined by "; " are translated one by one; unknown text stays as it is."""
    if lang == "en" or not text:
        return text
    exact, patterns = _compiled(lang)
    if text in exact:
        return exact[text]
    words = WORDS.get(lang, {})
    for rx, out in patterns:
        m = rx.match(text)
        if m:
            return out.format(**{k: words.get(v, v) for k, v in m.groupdict().items()})
    if "; " in text:  # several checks joined into one message
        return " ".join(tr(p, lang) for p in text.split("; "))
    return text


def tr_tree(value: Any, lang: str) -> Any:
    """Translate the messages inside a response body: "detail" / "message" texts and every text in an "errors" list."""
    if lang == "en":
        return value
    if isinstance(value, list):
        return [tr_tree(x, lang) for x in value]
    if not isinstance(value, dict):
        return value
    out: dict[str, Any] = {}
    for k, v in value.items():
        if k in ("detail", "message") and isinstance(v, str):
            out[k] = tr(v, lang)
        elif k == "errors" and isinstance(v, list):
            out[k] = [tr(x, lang) if isinstance(x, str) else tr_tree(x, lang) for x in v]
        else:
            out[k] = tr_tree(v, lang)
    return out
