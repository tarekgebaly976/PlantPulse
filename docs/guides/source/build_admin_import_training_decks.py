"""PlantPulse – two more hands-on training decks, Arabic or English from the same slides:
  admin  – administration, shifts and the weekly maintenance schedule
  import – uploading and importing data (with the kit of build_import_training_kit.py: one folder per group)
The trainees work in pairs on laptops in the public demo. Same look and helpers as build_interactive_training_deck.py.
argv: out.pptx ar|en admin|import

Only what the app has: the steps follow the screens and the work instructions (build_work_instructions.py)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, LANG, DECK = sys.argv[1], sys.argv[2], sys.argv[3]
AR = LANG == "ar"
FOOT = {("admin", True): "PlantPulse · تدريب الإدارة والورديات · ديسمبر 2026", ("admin", False): "PlantPulse · Administration and shifts training · December 2026",
        ("import", True): "PlantPulse · تدريب رفع البيانات واستيرادها · ديسمبر 2026", ("import", False): "PlantPulse · Data upload and import training · December 2026"}[(DECK, AR)]
_src = open(os.path.join(HERE, "build_interactive_training_deck.py"), encoding="utf-8").read()
_src = _src[: _src.index("ACC = {")]
_src = _src.replace('"PlantPulse · تدريب تفاعلي على الهاتف · ديسمبر 2026"', repr(FOOT)).replace('"PlantPulse · Hands-on training on the phone · December 2026"', repr(FOOT))
sys.argv = [sys.argv[0], OUT, LANG]
exec(_src)  # noqa: S102 – helpers: L, slide, text, rect, card, cards, table, flow, step, qr, bullets_slide, colours, M, W, H, N

if AR:
    import re

    _text = text
    _FILE = re.compile(r"([0-9A-Za-z_<>.-]*[0-9]_[A-Za-z_]+\.(?:xlsx|csv))")

    def text(sl, x, y, w, h, s, *a, **k):  # noqa: F811
        """File names inside Arabic sentences keep their left-to-right order."""
        fix = (lambda t: _FILE.sub("\u2066\\1\u2069", t))
        return _text(sl, x, y, w, h, [fix(t) for t in s] if isinstance(s, list) else fix(s), *a, **k)


ADMIN, MGR, PLAN, ENG, REL = ("admin@demo.example.com", "manager@demo.example.com", "planner@demo.example.com", "engineer@demo.example.com",
                             "reliability@demo.example.com")


def cover(title, sub, tag, notes):
    sl = slide("", "", notes, dark=True)
    text(sl, M, Inches(1.9), Inches(11.5), Inches(1.2), "PlantPulse", 60, True, WHITE)
    text(sl, M, Inches(3.05), Inches(11.5), Inches(0.8), title, 32, False, AMBER)
    text(sl, M, Inches(4.0), Inches(11.5), Inches(1.4), sub, 20, color=RGBColor.from_string("DCE6E8"))
    text(sl, M, Inches(5.9), Inches(11.5), Inches(0.5), tag, 14, color=RGBColor.from_string("9FB3B8"))


def panel(kicker, title, notes, l1, v1, l2, v2, do, check, colour=TEAL, do_title=None, check_title=None):
    """Like step(), with free labels on the left panel: e.g. where in the app + which file."""
    sl = slide(kicker, title, notes)
    rect(sl, M, Inches(1.85), Inches(3.6), Inches(4.9), colour)
    text(sl, M + Inches(0.2), Inches(2.05), Inches(3.2), Inches(0.5), l1, 15, True, AMBER)
    text(sl, M + Inches(0.2), Inches(2.5), Inches(3.2), Inches(1.6), v1, 18, True, WHITE)
    text(sl, M + Inches(0.2), Inches(4.2), Inches(3.2), Inches(0.5), l2, 15, True, AMBER)
    text(sl, M + Inches(0.2), Inches(4.65), Inches(3.2), Inches(1.9), ltr(v2), 13, False, WHITE)
    x2 = M + Inches(3.9)
    w2 = W - M - x2
    card(sl, x2, Inches(1.85), w2, Inches(3.3), do_title or L("الخطوات", "Steps"), "\n".join(do), bsize=16)
    card(sl, x2, Inches(5.35), w2, Inches(1.4), check_title or L("تحقق من", "Check"), check, accent=AMBER, bsize=15)
    return sl


def ltr(s):
    """File names and e-mails keep their left-to-right order inside Arabic text."""
    return "\n".join("\u2066" + ln + "\u2069" for ln in s.split("\n")) if AR else s


def agenda(rows, notes):
    sl = slide(L("خطة اليوم", "Today's plan"), L(f"{len(rows) - 1} أجزاء", f"{len(rows) - 1} parts"), notes)
    table(sl, rows, [3.6, 6.4, 2.1], Inches(1.9), 15)


# =====================================================================================================================
if DECK == "admin":
    WHERE, ACCT = L("أين في التطبيق", "Where in the app"), L("الحساب", "Account")
    cover(L("تدريب تفاعلي: الإدارة والورديات والجدول الأسبوعي", "Hands-on: administration, shifts, weekly schedule"),
          L("المستخدمون والأقسام والصلاحيات وإعدادات المصنع، ثم الورديات وجدول المناوبات وتسليم الوردية ومصفوفة المهارات، "
            "ثم الجدول الأسبوعي للصيانة من الاقتراح إلى الاعتماد النهائي",
            "Users, departments, permissions and plant settings; then shift types, the roster, shift handover and the skill matrix; "
            "then the weekly maintenance schedule from proposal to final approval"),
          L("لمسؤولي النظام ومديري الصيانة والمخططين والمهندسين · نحو ساعتين ونصف · النظام التجريبي العام",
            "For administrators, maintenance managers, planners and engineers · about 2.5 hours · public demo"),
          L("التدريب على أجهزة لابتوب، متدربان على كل جهاز، في النظام التجريبي العام. كل خطوة ينفّذها المتدربون بأنفسهم.",
            "Laptops, two trainees per laptop, in the public demo. The trainees do every step themselves."))
    bullets_slide(L("قبل أن نبدأ", "Before we start"), L("قواعد هذا التدريب", "Rules for this training"),
                  L("حساب مسؤول النظام في النظام التجريبي مشترك مع كل زوار الموقع حتى إعادة الضبط الليلية. لذلك نغيّر فقط ما تطلبه الشرائح، "
                    "ونكتفي بالمشاهدة في شاشات الأدوار وسير العمل وإعدادات المصنع.",
                    "The demo's administrator account is shared with every visitor until the nightly reset. So we change only what the slides ask, "
                    "and only look at the Roles, Workflow and Plant settings screens."),
                  L(["نعمل على لابتوب، متدربان على كل جهاز، في النظام التجريبي العام (بيانات عيّنات تعود إلى حالتها كل ليلة).",
                     "كل مجموعة لها رقم (1، 2، 3…) يظهر في أسماء ما تنشئه، حتى لا تختلط أعمال المجموعات.",
                     "في شاشات «الأدوار والصلاحيات» و«سير العمل» و«المصنع»: نشاهد ونفهم، ولا نحفظ تغييرات.",
                     "لا تغيّروا كلمة مرور الحسابات المشتركة للنظام التجريبي ولا تعطّلوها.",
                     "ملفات Excel المطلوبة في مجلد المجموعة من حقيبة التدريب (الملف 11 للمستخدمين)."],
                    ["Laptops, two trainees each, in the public demo (sample data, put back every night).",
                     "Each group has a number (1, 2, 3…) used in the names of what it creates, so groups do not mix.",
                     "On the Roles and permissions, Workflow and Plant screens: look and understand, do not save changes.",
                     "Do not change the password of, or disable, the shared demo accounts.",
                     "The Excel files are in your group's folder of the training kit (file 11 for users)."]))
    agenda(L([["الجزء", "المحتوى", "المدة"],
              ["1. المستخدمون والصلاحيات", "مستخدم جديد، الأقسام، استيراد المستخدمين، الأدوار والصلاحيات، سير العمل", "45 دقيقة"],
              ["2. إعدادات المصنع", "الأقسام ورموز الأعطال، إعدادات المصنع، Auto / Manual، الملخص اليومي، السجلات", "25 دقيقة"],
              ["استراحة", "", "10 دقائق"],
              ["3. الورديات والمهارات", "أنواع الورديات، الفرق، جدول المناوبات من Excel، القوى العاملة، تسليم الوردية، مصفوفة المهارات", "45 دقيقة"],
              ["4. الجدول الأسبوعي", "التحضير، الاقتراح، التعديل اليدوي، اعتماد المهندس ثم المدير", "25 دقيقة"],
              ["5. الختام", "مراجعة وأسئلة", "10 دقائق"]],
             [["Part", "Contents", "Time"],
              ["1. Users and permissions", "New user, departments, importing users, roles and permissions, workflow", "45 min"],
              ["2. Plant set-up", "Departments and failure codes, plant settings, Auto / Manual, daily summary, logs", "25 min"],
              ["Break", "", "10 min"],
              ["3. Shifts and skills", "Shift types, teams, roster from Excel, manpower, shift handover, skill matrix", "45 min"],
              ["4. Weekly schedule", "Prepare, propose, change by hand, engineer then manager approval", "25 min"],
              ["5. Wrap-up", "Review and questions", "10 min"]]),
           L("التوقيت تقريبي.", "Times are approximate."))
    cards(L("الإدارة", "Administration"), L("ماذا في شاشة الإدارة؟", "What is in Administration?"),
          L("جولة سريعة على التبويبات قبل العمل. كل تبويب له شريحة لاحقًا.", "A quick tour of the tabs before working. Each has its own slide later."),
          L([("المستخدمون", "مستخدم جديد، تعديل، كلمة مرور مؤقتة، تعطيل، إزالة، استيراد من Excel"),
             ("الأقسام / رموز الأعطال", "أقسام المصنع، ورموز العَرَض والمشكلة والسبب والعلاج"),
             ("الأدوار والصلاحيات", "ما يُسمح لكل دور به"),
             ("سير العمل", "من يحرّك أمر العمل من حالة إلى أخرى"),
             ("المصنع", "الاسم، المنطقة الزمنية، العملة، ساعات العمل اليومية"),
             ("Daily summary", "ملخص يومي بالبريد لكل مستلم حسب أقسامه"),
             ("استيراد / تهيئة البيانات", "سجل أوامر العمل وقطع الغيار، وإرسال البيانات إلى PlantPulse"),
             ("رموز التكامل / سجل التدقيق / الأعمال", "ربط الأنظمة الأخرى، من فعل ماذا، الأعمال الخلفية")],
            [("Users", "New user, edit, temporary password, disable, remove, import from Excel"),
             ("Departments / Failure codes", "The plant's departments; symptom, problem, cause and remedy codes"),
             ("Roles and permissions", "What each role is allowed to do"),
             ("Workflow", "Who moves a work order from one status to the next"),
             ("Plant", "Name, time zone, currency, working hours per day"),
             ("Daily summary", "A daily e-mail per recipient, for their departments"),
             ("Import / Data onboarding", "Work order and spare-parts history; sending data to PlantPulse"),
             ("Integration tokens / Audit log / Jobs", "Links to other systems, who did what, background jobs")]),
          cols=2, h=Inches(4.9), bsize=13)

    K1 = L("الجزء الأول · المستخدمون والصلاحيات", "Part 1 · Users and permissions")
    panel(K1, L("1. إضافة مستخدم جديد", "1. Add a new user"),
          L("كل مجموعة تضيف شخصًا واحدًا باسم يحمل رقمها. الدور يحدد ما يراه ويفعله، والأقسام تحدد أي معدات يرى.",
            "Each group adds one person with its number in the name. The role decides what they can do; the departments decide which equipment they see."),
          WHERE, L("الإدارة ← المستخدمون ← مستخدم جديد", "Administration › Users › New user"), ACCT, ADMIN,
          L(["الاسم: «فني المجموعة 1»، والبريد مثل grp1.tech@demo.example.com", "الدور: Technician، والقسم: UTIL، والتخصص: Mechanical",
             "أجر الساعة (يُستخدم في تكلفة العمالة) وكلمة مرور مؤقتة قوية", "حفظ، ثم سجّل الدخول به في نافذة خاصة وغيّر كلمة المرور"],
            ["Name \"Group 1 technician\", e-mail like grp1.tech@demo.example.com", "Role Technician, department UTIL, trade Mechanical",
             "Hourly rate (used for labour cost) and a strong temporary password", "Save; sign in with it in a private window and change the password"]),
          L("المستخدم الجديد يرى معدات قسم UTIL فقط", "The new user sees only the UTIL department's equipment"))
    panel(K1, L("2. الأقسام: من يرى ماذا؟", "2. Departments: who sees what?"),
          L("المستخدم المرتبط بقسم يرى ويعمل على معدات ذلك القسم فقط: أوامر العمل والبلاغات والصيانة الوقائية والتزييت والقياسات والمؤشرات. "
            "اتركوا المديرين والمخططين والمهندسين على «كل الأقسام».",
            "A user with a department sees and works only on that department's equipment: work orders, requests, PM, lubrication, condition monitoring, KPIs. "
            "Leave managers, planners and engineers on All departments."),
          WHERE, L("الإدارة ← المستخدمون ← عمود الأقسام", "Administration › Users › Departments column"), ACCT, ADMIN,
          L(["أضيفوا قسمًا ثانيًا لمستخدم مجموعتكم (مثل UTIL + WWT)", "القسم الأول هو القسم الرئيسي", "علامة X في الحقل = كل الأقسام",
             "سجّلوا الدخول بالمستخدم وقارنوا قائمة أوامر العمل قبل التغيير وبعده"],
            ["Add a second department to your group's user (e.g. UTIL + WWT)", "The first one is the main department", "The X in the field = All departments",
             "Sign in as the user and compare the work order list before and after"]),
          L("القوائم والمؤشرات تتغير حسب الأقسام", "Lists and KPIs change with the departments"))
    panel(K1, L("3. تعديل، كلمة مرور مؤقتة، تعطيل، إزالة", "3. Edit, reset password, disable, remove"),
          L("على مستخدم المجموعة فقط، وليس على الحسابات المشتركة للنظام التجريبي.", "On your group's user only – never on the shared demo accounts."),
          WHERE, L("الإدارة ← المستخدمون", "Administration › Users"), ACCT, ADMIN,
          L(["تعديل: الدور أو التخصص أو أجر الساعة", "إعادة تعيين كلمة المرور: كلمة مؤقتة يغيّرها المستخدم بعد الدخول", "تعطيل: يوقف الدخول فورًا",
             "إزالة من المصنع: يبقى اسمه على السجلات السابقة، ويمكن إضافة البريد لاحقًا"],
            ["Edit: role, trade or hourly rate", "Reset password: a temporary one the user changes after signing in", "Disable: stops sign-in at once",
             "Remove from plant: the name stays on past records; the e-mail can be added again later"]),
          L("المستخدم المعطّل لا يستطيع الدخول", "A disabled user cannot sign in"))
    panel(K1, L("4. استيراد المستخدمين من Excel", "4. Import users from Excel"),
          L("الطريقة الأسرع لفريق كامل. الملف 11 في حقيبة التدريب جاهز: ثلاثة أشخاص لكل مجموعة. كلمات المرور المؤقتة تظهر مرة واحدة فقط.",
            "The fastest way for a whole team. File 11 of the training kit is ready: three people per group. Temporary passwords are shown only once."),
          WHERE, L("الإدارة ← المستخدمون ← استيراد المستخدمين (Excel)", "Administration › Users › Import users (Excel)"), L("الملف", "File"),
          L("11_users.xlsx من مجلد المجموعة", "11_users.xlsx from your group's folder"),
          L(["«تحميل المستخدمين الحاليين» لرؤية شكل الملف (كل مستخدمي المصنع)", "اختر الملف 11 واضغط معاينة: جديد، متغيّر، دون تغيير، والأخطاء",
             "استيراد، ثم «حفظ كلمات المرور (CSV)»", "لا يُحذف أحد بالاستيراد؛ اكتب yes في reset_password لكلمة مؤقتة جديدة"],
            ["\"Download current users\" to see the file layout (everyone in the plant)", "Choose file 11 and Preview: new, changed, unchanged, errors",
             "Import, then \"Save passwords (CSV)\"", "Nobody is removed by an import; yes in reset_password gives a new temporary password"]),
          L("3 مستخدمين جدد في القائمة، وملف كلمات المرور محفوظ", "3 new users in the list, passwords file saved"))
    panel(K1, L("5. الأدوار والصلاحيات (مشاهدة فقط)", "5. Roles and permissions (look only)"),
          L("اشرح المصفوفة: دور في كل عمود وصلاحية في كل سطر. التغيير يطبّق على كل المستخدمين بهذا الدور. الأدوار الأساسية تعود للأصل بزر Reset. "
            "في النظام التجريبي لا نحفظ تغييرات.",
            "Explain the matrix: one role per column, one permission per row. A change applies to everyone with that role. Built-in roles can be reset. "
            "In the demo we do not save changes."),
          WHERE, L("الإدارة ← الأدوار والصلاحيات", "Administration › Roles and permissions"), ACCT, ADMIN,
          L(["اختر دور Technician وراجع ما هو مسموح له", "قارن بدور Planner ودور Maintenance Manager", "لاحظ صلاحيات الاعتماد والإغلاق وإدارة المستخدمين",
             "سؤال: لماذا لا يملك مدير الصيانة صلاحية إدارة المستخدمين افتراضيًا؟"],
            ["Choose Technician and read what it may do", "Compare with Planner and Maintenance Manager", "Notice approve, close and user-management permissions",
             "Question: why does the maintenance manager not manage users by default?"]),
          L("كل متدرب يعرف أي دور يناسب كل وظيفة في مصنعه", "Everyone knows which role fits each job in their plant"))
    panel(K1, L("6. سير العمل (مشاهدة فقط)", "6. Workflow (look only)"),
          L("كل انتقال بين حالتين يحتاج صلاحية معينة، ويمكن إيقافه. هكذا يُضبط مسار الاعتماد حسب المصنع.",
            "Every move between two statuses needs a given permission and can be switched off. That is how each plant sets its approval path."),
          WHERE, L("الإدارة ← سير العمل", "Administration › Workflow"), ACCT, ADMIN,
          L(["اقرأ الجدول: من، إلى، الصلاحية، مفعّل", "ابحث عن: فرز ← بانتظار الاعتماد ← معتمد", "ابحث عن: بانتظار المراجعة ← مكتمل ← مغلق",
             "سؤال: ماذا يحدث لو أُوقف انتقال «فرز ← معتمد»؟"],
            ["Read the table: from, to, permission, active", "Find Triage → Awaiting approval → Approved", "Find Awaiting review → Completed → Closed",
             "Question: what happens if Triage → Approved is switched off?"]),
          L("فهم من يعتمد كل خطوة في المصنع", "Who approves each step in the plant"))

    K2 = L("الجزء الثاني · إعدادات المصنع", "Part 2 · Plant set-up")
    panel(K2, L("7. الأقسام ورموز الأعطال", "7. Departments and failure codes"),
          L("رموز الأعطال تُستخدم عند البلاغ (العَرَض) وعند الإنهاء (المشكلة والسبب والعلاج). الاستيراد يحدّث الرموز الموجودة ويضيف الجديدة، ولا يحذف شيئًا.",
            "Failure codes are used when reporting (symptom) and when finishing (problem, cause, remedy). The import updates existing codes and adds new ones; nothing is deleted."),
          WHERE, L("الإدارة ← الأقسام / رموز الأعطال", "Administration › Departments / Failure codes"), ACCT, ADMIN,
          L(["الأقسام: راجع الرمز والاسم والنوع (لا نضيف في النظام التجريبي)", "رموز الأعطال: ابحث عن bearing وعن PMP",
             "«استيراد رموز الأعطال (Excel)»: نزّل القائمة الحالية وانظر الأعمدة", "kind: symptom / problem / cause / remedy، ثم code، description، equipment_type"],
            ["Departments: code, name, type (we add none in the demo)", "Failure codes: search for bearing and for PMP",
             "\"Import failure codes (Excel)\": download the current list and look at the columns", "kind: symptom / problem / cause / remedy, then code, description, equipment_type"]),
          L("معرفة من أين تأتي قوائم الأعطال في أمر العمل", "Where the failure lists on a work order come from"))
    panel(K2, L("8. إعدادات المصنع و Auto / Manual", "8. Plant settings and Auto / Manual"),
          L("Auto: النظام ينشئ أوامر الصيانة الوقائية وجولات القياس ومسارات التزييت بنفسه. Manual: تنتظر في «بانتظار الإطلاق» حتى تُطلق. "
            "مفيد عند بداية التشغيل بعد استيراد الخطط.",
            "Auto: the system creates the PM work orders, PdM rounds and lubrication routes by itself. Manual: they wait in \"Waiting for release\" until released. "
            "Useful when starting after importing the plans."),
          WHERE, L("الإدارة ← المصنع؛ الصيانة الوقائية ← Auto / Manual", "Administration › Plant; Preventive maintenance › Auto / Manual"), ACCT, ADMIN,
          L(["المصنع: الاسم، المنطقة الزمنية، العملة، ساعات العمل اليومية (مشاهدة)", "الصيانة الوقائية ← Auto / Manual: الوضع لكل قسم",
             "تبويب «بانتظار الإطلاق»: الخطط المستحقة بدون أمر عمل", "سؤال: متى نختار Manual لقسم؟"],
            ["Plant: name, time zone, currency, working hours per day (look)", "Preventive maintenance › Auto / Manual: the mode per department",
             "\"Waiting for release\" tab: due occurrences without a work order", "Question: when do we choose Manual for a department?"]),
          L("فهم متى تُنشأ أوامر العمل المخططة", "When planned work orders are created"))
    panel(K2, L("9. الملخص اليومي والسجلات", "9. Daily summary and logs"),
          L("الملخص اليومي: كل مستلم يحصل على أقسامه: المستحق اليوم، المتأخر، المكتمل، الأعطال المفتوحة، الالتزام بالصيانة الوقائية، تنبيهات القياس الحرجة. "
            "النظام التجريبي لا يرسل بريدًا.",
            "Daily summary: each recipient gets their departments: due today, overdue, completed, open breakdowns, PM compliance, critical condition alerts. "
            "The demo sends no e-mail."),
          WHERE, L("الإدارة ← Daily summary / سجل التدقيق / الأعمال / رموز التكامل", "Administration › Daily summary / Audit log / Jobs / Integration tokens"),
          ACCT, ADMIN,
          L(["Daily summary: من يستلم ومتى", "سجل التدقيق: ابحث عن المستخدم الذي أنشأته مجموعتك", "الأعمال: الأعمال الخلفية ونتائجها",
             "رموز التكامل: لربط أنظمة أخرى (مشاهدة)"],
            ["Daily summary: who receives it and when", "Audit log: find the user your group created", "Jobs: background jobs and their results",
             "Integration tokens: for linking other systems (look)"]),
          L("سجل التدقيق يُظهر من أنشأ المستخدم ومتى", "The audit log shows who created the user and when"))

    K3 = L("الجزء الثالث · الورديات والمهارات", "Part 3 · Shifts and skills")
    panel(K3, L("10. أنواع الورديات والفرق", "10. Shift types and teams"),
          L("رموز الورديات هي ما يُكتب في جدول المناوبات: مثل D نهاري 12 ساعة، N ليلي 12 ساعة، G عادي 10 ساعات. الساعات تُحسب قوى عاملة متاحة. "
            "الفريق له نمط ورديات يمكن توليد الجدول منه.",
            "Shift codes are what the roster uses: e.g. D day 12 h, N night 12 h, G general 10 h. The hours count as available manpower. "
            "A team has a shift pattern the roster can be generated from."),
          WHERE, L("المناوبات والتسليم ← أنواع الورديات / الفرق", "Shifts & handover › Shift types / Teams"), ACCT, MGR,
          L(["أنواع الورديات: راجع الرموز والأوقات والساعات", "الفرق: افتح Mechanical Crew A، وأعضاءه ونمطه", "«توليد من النمط»: كيف يُملأ الجدول من نمط الفريق",
             "سؤال: ما رموز الورديات في مصنعكم؟"],
            ["Shift types: codes, times and hours", "Teams: open Mechanical Crew A, its members and pattern", "\"Generate from pattern\": filling the roster from the team pattern",
             "Question: what shift codes does your plant use?"]),
          L("الرموز في الجدول تطابق أنواع الورديات", "The roster codes match the shift types"))
    panel(K3, L("11. جدول المناوبات من Excel", "11. Roster from Excel"),
          L("القالب يُنزّل من التطبيق ويحتوي كل من له حساب، ومعبأ بما هو محفوظ. كل خلية يوم فيها قائمة: رموز الورديات و OFF و L (إجازة) و A (غياب). "
            "اترك الخلية فارغة = بدون تغيير. الأسماء غير الموجودة يمكن إنشاؤها كفنيين.",
            "The template comes from the app with everyone who has an account, pre-filled with the saved roster. Each day cell has a list: the shift codes, OFF, "
            "L (leave), A (absence). Blank = no change. Names not in the system can be created as technicians."),
          WHERE, L("المناوبات والتسليم ← استيراد جدول الورديات (Excel)", "Shifts & handover › Import roster (Excel)"), ACCT, MGR,
          L(["من / إلى: الأسبوع القادم (حتى 62 يومًا)، ثم «تنزيل قالب الجدول»", "في Excel: «Enable Editing»، وغيّر 3 خلايا (مثل L لإجازة يوم الثلاثاء)",
             "اختر الملف واضغط معاينة: الأشخاص، الإدخالات، التواريخ، الأسماء غير المعروفة", "استيراد، ثم افتح تبويب جدول المناوبات"],
            ["From / To: next week (up to 62 days), then \"Download roster template\"", "In Excel: Enable Editing, change 3 cells (e.g. L for leave on Tuesday)",
             "Choose the file and Preview: people, entries, dates, unknown names", "Import, then open the Roster tab"]),
          L("التغييرات ظاهرة في جدول المناوبات", "The changes show in the roster"))
    panel(K3, L("12. القوى العاملة وتسليم الوردية", "12. Manpower and shift handover"),
          L("القوى العاملة: الساعات المخططة مقابل الساعات في الجدول، والعمل الإضافي، والاستدعاء. تسليم الوردية: ما يسلّمه المغادر للقادم مكتوبًا.",
            "Manpower: planned hours against rostered hours, overtime and call-out. Shift handover: what the outgoing person hands to the incoming one, in writing."),
          WHERE, L("المناوبات والتسليم ← القوى العاملة / تسليم المناوبات", "Shifts & handover › Manpower / Handovers"), ACCT, L(f"{ADMIN}\n(أو المشرف)", f"{ADMIN}\n(or a supervisor)"),
          L(["القوى العاملة: قارن الساعات المخططة بساعات الجدول لكل يوم", "«تسليم جديد»: المغادر والقادم",
             "الأعطال المفتوحة، العمل المعلّق، التصاريح المعلّقة", "ملاحظات المعدات، مخاوف السلامة، المخاطر التشغيلية الحرجة"],
            ["Manpower: planned against rostered hours per day", "\"New handover\": outgoing and incoming person",
             "Outstanding breakdowns, pending work, pending permits", "Equipment abnormalities, safety concerns, critical operational risks"]),
          L("تسليم محفوظ يراه القادم", "A saved handover the incoming person can read"))
    panel(K3, L("13. مصفوفة المهارات", "13. Skill matrix"),
          L("المستوى 1 أساسي (تحت إشراف)، 2 مستقل، 3 خبير. الألوان: أخضر شهادة سارية، أصفر تنتهي خلال 30 يومًا، أحمر منتهية. "
            "الجدول الأسبوعي وفحص الإسناد يستخدمان هذه البيانات.",
            "Level 1 basic (supervised), 2 independent, 3 expert. Colours: green valid certificate, amber expires within 30 days, red expired. "
            "The weekly schedule and the assignment check use these data."),
          WHERE, L("المناوبات والتسليم ← مصفوفة المهارات", "Shifts & handover › Skill matrix"), ACCT, ENG,
          L(["اقرأ الألوان والسطر الأخير: عدد المؤهلين لكل مهارة", "اضغط خلية: المستوى وتاريخ انتهاء الشهادة، ثم حفظ",
             "«مهارة جديدة»: الاسم، الفئة، التخصص، وهل تحتاج شهادة", "سؤال: أي مهارة في مصنعكم يملكها شخص واحد فقط؟"],
            ["Read the colours and the last row: qualified people per skill", "Click a cell: level and certificate expiry, then Save",
             "\"New skill\": name, category, trade, certificate required or not", "Question: which skill in your plant has only one person?"]),
          L("خلية تغيّر لونها بعد تعديل تاريخ الشهادة", "A cell changes colour after editing the certificate date"))
    panel(K3, L("14. المهارات التي يحتاجها العمل", "14. Skills a job needs"),
          L("تُضاف المهارات إلى خطة العمل (Job plan) فتنتقل إلى أوامر العمل الناتجة. عند إسناد شخص بلا المهارة يظهر تحذير يشرح السبب.",
            "Skills added to a job plan go to the work orders made from it. Assigning someone without the skill shows a warning with the reason."),
          WHERE, L("الصيانة الوقائية ← خطط العمل ← المهارات؛ أمر العمل ← التفاصيل", "Preventive maintenance › Job plans › Skills; work order › Details"),
          ACCT, PLAN,
          L(["افتح خطة عمل واضغط «المهارات» ثم أضف مهارة بحد أدنى للمستوى", "افتح أمر عمل وأضف مهارة مطلوبة",
             "أسند أمر العمل لشخص بلا المهارة واقرأ التحذير", "الجدول الأسبوعي يضع المؤهلين فقط"],
            ["Open a job plan, press Skills and add a skill with a minimum level", "Open a work order and add a required skill",
             "Assign it to someone without the skill and read the warning", "The weekly schedule places qualified people only"]),
          L("التحذير يشرح لماذا الشخص غير مؤهل", "The warning explains why the person is not qualified"))

    K4 = L("الجزء الرابع · الجدول الأسبوعي للصيانة", "Part 4 · Weekly maintenance schedule")
    sl = slide(K4, L("من الاقتراح إلى الاعتماد النهائي", "From proposal to final approval"),
               L("النظام التجريبي فيه أوامر عمل معتمدة للأسبوع القادم ومهارات وجدول مناوبات، لذلك يمكن اقتراح الأسبوع القادم مباشرة.",
                 "The demo has approved work for next week, skills and a roster, so next week can be proposed straight away."))
    flow(sl, L(["الجدول والمهارات", "نوافذ إيقاف الخط", "اقتراح الجدول", "تعديل يدوي", "اعتماد المهندس", "الاعتماد النهائي"],
               ["Roster and skills", "Line stop windows", "Propose schedule", "Change by hand", "Engineer approval", "Final approval"]), Inches(2.0))
    text(sl, M, Inches(3.5), W - 2 * M, Inches(3.0), L(
        ["الأسبوع من الأحد إلى السبت افتراضيًا، ويمكن 1 إلى 31 يومًا، للمصنع كله أو لقسم.",
         "المحسِّن يضع أوامر العمل المعتمدة المفتوحة على شخص ويوم: التخصص، المهارات، الشهادات السارية، ووجود مشرف أو مهندس في الوردية للعزل والتصاريح.",
         "بعد الاعتماد النهائي يحصل كل أمر عمل على موعده والفني، ويظهر في «أعمالي»."],
        ["A week is Sunday to Saturday by default (1 to 31 days), for the whole plant or one department.",
         "The optimiser places the approved open work on a person and a day: trade, skills, valid certificates, a supervisor or engineer on shift for LOTO and permits.",
         "After the final approval every work order gets its date and technician and shows in \"My work\"."]), 17, color=INK2, bullets=True)
    panel(K4, L("15. اقتراح الأسبوع القادم", "15. Propose next week"),
          L("اطلب من كل مجموعة قراءة سبب تأجيل كل عمل مؤجل. بدون ساعات مقدرة لا يمكن جدولة العمل.",
            "Ask each group to read why each deferred job was deferred. Without estimated hours a job cannot be scheduled."),
          WHERE, L("الصيانة ← جدول الصيانة", "Maintenance › Maintenance schedule"), ACCT, PLAN,
          L(["اختر الأسبوع القادم، وراجع شبكة الجدول: من يعمل ومتى", "نوافذ إيقاف الخط: أضف نافذة، أو انسخ من الفترة السابقة",
             "حدد أقصى ساعات إضافية في اليوم، ثم «اقتراح الجدول»", "اقرأ: المجدول، الساعات المخططة، المؤجل وسببه، الإضافي، التحذيرات"],
            ["Choose next week; check the roster grid: who works when", "Line stop windows: add one, or copy from the previous period",
             "Set max overtime per day, then \"Propose schedule\"", "Read: scheduled, planned hours, deferred and why, overtime, warnings"]),
          L("أسباب التأجيل: بدون ساعات، أطول من وردية، شهادة غير سارية…", "Deferral reasons: no hours, longer than a shift, certificate expired…"))
    panel(K4, L("16. التعديل اليدوي والاعتماد على مرحلتين", "16. Hand changes and two-step approval"),
          L("التعديلات اليدوية تُثبَّت: «اقتراح مرة أخرى» يحافظ عليها. أي تغيير بعد اعتماد المهندس يعيد الأسبوع إلى المهندس. مدير الصيانة فقط يعيد فتح أسبوع معتمد.",
            "Hand changes are pinned: proposing again keeps them. Any change after the engineer's approval sends the week back to the engineer. "
            "Only the maintenance manager can reopen an approved week."),
          L("من ينفّذ", "Who"), L("المخطط ← المهندس ← مدير الصيانة", "Planner → engineer → maintenance manager"), ACCT, f"{PLAN}\n{ENG}\n{MGR}",
          L(["المخطط: انقل عملًا إلى يوم أو شخص آخر، و«ضع» عملًا مؤجلًا", "المهندس: «اعتماد (مهندس)» أو «إعادة» مع تعليق",
             "المدير: «الاعتماد النهائي»: الأسبوع مقفل", "الفني: يجد أعماله بمواعيدها في «أعمالي»"],
            ["Planner: move a job to another day or person; place a deferred job", "Engineer: Approve (engineer), or Send back with a comment",
             "Manager: Final approval – the week is locked", "Technician: finds the jobs with their dates in \"My work\""]),
          L("أسبوع بحالة «معتمد» ومواعيد في أوامر العمل", "A week marked Approved and dates on the work orders"), colour=NAVY)

    bullets_slide(L("الختام", "Wrap-up"), L("مراجعة سريعة", "Quick review"),
                  L("أسئلة للقاعة؛ من يجيب يعرضها على الشاشة.", "Questions to the room; whoever answers shows it on screen."),
                  L(["ما الفرق بين الدور والقسم في المستخدم؟", "كيف أضيف 30 شخصًا مرة واحدة؟ وأين تظهر كلمات المرور؟",
                     "ماذا يعني Manual في الصيانة الوقائية؟", "ما الذي يجب ضبطه قبل استيراد جدول المناوبات؟",
                     "لماذا يؤجل الجدول الأسبوعي عملًا ما؟", "من يعتمد الأسبوع، وبأي ترتيب؟"],
                    ["What is the difference between a user's role and department?", "How do I add 30 people at once, and where do the passwords show?",
                     "What does Manual mean for PM?", "What must be set up before importing the roster?",
                     "Why does the weekly schedule defer a job?", "Who approves the week, and in which order?"]))

# =====================================================================================================================
else:
    FILE, CHECK = L("الملف", "File"), L("تحقق بعد الاستيراد", "Check after import")
    cover(L("تدريب تفاعلي: رفع البيانات واستيرادها", "Hands-on training: uploading and importing data"),
          L("من ملف Excel إلى نظام جاهز: المعدات، قطع الغيار، الصيانة الوقائية، التزييت، القياسات وقراءاتها السابقة، تاريخ الأعطال، "
            "خطة العمل، الإيقاف، المستخدمون، جدول المناوبات، ثم إرسال بياناتكم إلى PlantPulse",
            "From an Excel file to a working system: equipment, spare parts, PM, lubrication, condition monitoring and past readings, breakdown history, "
            "work plan, shutdown, users, roster – and sending your own data to PlantPulse"),
          L("لمسؤولي النظام والمخططين ومهندسي الاعتمادية · نحو ساعتين ونصف · النظام التجريبي العام وحقيبة ملفات التدريب",
            "For administrators, planners and reliability engineers · about 2.5 hours · public demo and the training file kit"),
          L("لابتوب لكل متدربين. كل مجموعة لها مجلد في حقيبة التدريب (Group-1، Group-2…) بأكواد خاصة بها، فلا تختلط المجموعات في النظام التجريبي المشترك.",
            "One laptop per two trainees. Each group has its own folder in the training kit (Group-1, Group-2…) with its own codes, so groups do not clash in the shared demo."))
    bullets_slide(L("قبل أن نبدأ", "Before we start"), L("قواعد هذا التدريب", "Rules for this training"),
                  L("وزّع مجلدات المجموعات قبل البدء. كل مجموعة تستورد مجلدها فقط وبالترتيب. الحساب: مسؤول النظام في النظام التجريبي لأنه يملك كل صلاحيات الاستيراد.",
                    "Hand out the group folders first. Each group imports its own folder only, in order. Account: the demo administrator, which has every import permission."),
                  L(["سيناريو اليوم: ركّب المصنع منظومة مياه تبريد جديدة، ونُدخلها في PlantPulse من ملفات Excel.",
                     "كل مجموعة تستخدم مجلدها فقط (Group-1، Group-2…) وبترتيب أرقام الملفات.",
                     "دائمًا: معاينة أولًا، ثم استيراد فقط عندما تكون الأخطاء 0.",
                     "الحساب: admin@demo.example.com، وكلمة المرور يقرؤها المدرّب.",
                     "النظام التجريبي يعود إلى بياناته الأصلية كل ليلة، فيمكن إعادة التدريب بنفس الملفات."],
                    ["Today's scenario: the plant installed a new cooling water system; we bring it into PlantPulse from Excel files.",
                     "Each group uses its own folder only (Group-1, Group-2…), in the order of the file numbers.",
                     "Always: Preview first, then Import only when errors are 0.",
                     "Account: admin@demo.example.com; the trainer reads out the password.",
                     "The demo goes back to its sample data every night, so the training can be repeated with the same files."]))
    agenda(L([["الجزء", "المحتوى", "المدة"],
              ["1. القواعد الذهبية", "القالب، المعاينة، الأخطاء، الكل أو لا شيء، الترتيب؛ تمرين اكتشاف الأخطاء", "25 دقيقة"],
              ["2. الأساس", "المعدات، قطع الغيار", "20 دقيقة"],
              ["3. الخطط", "الصيانة الوقائية، التزييت، القياسات والقراءات السابقة", "35 دقيقة"],
              ["استراحة", "", "10 دقائق"],
              ["4. التاريخ والعمل", "تاريخ أوامر العمل وقطع الغيار، خطة العمل، الإيقاف، المستخدمون، جدول المناوبات", "35 دقيقة"],
              ["5. بعد الاستيراد وتهيئة البيانات", "التحقق، ملصقات QR، إرسال البيانات إلى PlantPulse", "20 دقيقة"],
              ["6. الختام", "مراجعة وأسئلة", "5 دقائق"]],
             [["Part", "Contents", "Time"],
              ["1. Golden rules", "Template, preview, errors, all or nothing, order; find-the-errors exercise", "25 min"],
              ["2. The base", "Equipment, spare parts", "20 min"],
              ["3. The plans", "PM, lubrication, condition monitoring and past readings", "35 min"],
              ["Break", "", "10 min"],
              ["4. History and work", "Work order and spare-parts history, work plan, shutdown, users, roster", "35 min"],
              ["5. After import; data onboarding", "Checks, QR labels, sending data to PlantPulse", "20 min"],
              ["6. Wrap-up", "Review and questions", "5 min"]]),
           L("التوقيت تقريبي.", "Times are approximate."))

    K1 = L("الجزء الأول · القواعد الذهبية", "Part 1 · Golden rules")
    sl = slide(K1, L("كل استيراد بنفس الخطوات الخمس", "Every import, the same five steps"),
               L("هذه الخطوات واحدة في كل شاشات الاستيراد. اكتبها على السبورة.", "These steps are the same on every import screen. Write them on the board."))
    flow(sl, L(["تنزيل القالب", "تعبئة سطر لكل عنصر", "معاينة", "إصلاح الأخطاء ثم معاينة", "استيراد عند 0 أخطاء"],
               ["Download template", "One row per item", "Preview", "Fix errors, preview again", "Import at 0 errors"]), Inches(2.0))
    text(sl, M, Inches(3.5), W - 2 * M, Inches(3.2), L(
        ["الكل أو لا شيء: إذا كان في سطر واحد خطأ، لا يُحفظ أي شيء.",
         "الأكواد الموجودة تظهر خطأ «موجود مسبقًا»: استيراد الملف نفسه مرتين لا يضاعف البيانات.",
         "تقرير الأخطاء errors.csv يمكن تنزيله؛ ملفات xlsx أو CSV بترميز UTF-8.",
         "الترتيب مهم: المعدات أولًا، لأن كل الخطط والتاريخ تشير إلى كود معدة موجود."],
        ["All or nothing: if one row has an error, nothing is saved.",
         "Codes that already exist are errors (\"already exists\"): importing the same file twice never doubles the data.",
         "The error report (errors.csv) can be downloaded; files are .xlsx or CSV in UTF-8.",
         "Order matters: equipment first, because every plan and history row points to an existing equipment code."]), 17, color=INK2, bullets=True)
    sl = slide(K1, L("خريطة الاستيراد: ماذا، أين، وبأي ترتيب", "Import map: what, where, in which order"),
               L("أرقام الملفات في حقيبة التدريب تتبع هذا الترتيب. الصلاحية المطلوبة بين قوسين.", "The kit's file numbers follow this order. Permission needed in brackets."))
    table(sl, L([["#", "البيانات", "أين في التطبيق"],
                 ["01", "المعدات (شجرة الأصول)", "الأصول ← استيراد"],
                 ["02", "قطع الغيار والرصيد الافتتاحي", "قطع الغيار ← استيراد"],
                 ["03", "خطط الصيانة الوقائية", "الصيانة الوقائية ← استيراد خطة"],
                 ["04", "نقاط ومسارات التزييت", "التزييت ← استيراد خطة"],
                 ["05", "نقاط القياس وحدودها", "مراقبة الحالة ← استيراد خطة"],
                 ["06", "القراءات السابقة", "مراقبة الحالة ← استيراد سجل القراءات"],
                 ["07 / 08", "تاريخ أوامر العمل وقطع الغيار من النظام القديم", "الإدارة ← استيراد"],
                 ["09", "خطة العمل (أوامر عمل جديدة)", "أوامر العمل ← استيراد"],
                 ["10", "خطة الإيقاف (Shutdown)", "التوقفات المخططة ← استيراد"],
                 ["11", "المستخدمون", "الإدارة ← المستخدمون ← استيراد المستخدمين"],
                 ["—", "جدول المناوبات / رموز الأعطال", "المناوبات والتسليم ← استيراد جدول الورديات / الإدارة ← رموز الأعطال"]],
                [["#", "Data", "Where in the app"],
                 ["01", "Equipment (asset tree)", "Assets › Import"],
                 ["02", "Spare parts and opening stock", "Spare parts › Import"],
                 ["03", "PM plans", "Preventive maintenance › Import plan"],
                 ["04", "Lubrication points and routes", "Lubrication › Import plan"],
                 ["05", "Measurement points and limits", "Condition monitoring › Import plan"],
                 ["06", "Past readings", "Condition monitoring › Import readings history"],
                 ["07 / 08", "Work order and spare-parts history from the old system", "Administration › Import"],
                 ["09", "Work plan (new work orders)", "Work orders › Import"],
                 ["10", "Shutdown plan", "Shutdowns › Import"],
                 ["11", "Users", "Administration › Users › Import users"],
                 ["—", "Roster / failure codes", "Shifts & handover › Import roster / Administration › Failure codes"]]),
          [1.3, 5.0, 5.8], Inches(1.75), 12)
    panel(K1, L("تمرين: اكتشف الأخطاء الخمسة", "Exercise: find the five mistakes"),
          L("معاينة فقط، بدون استيراد. كل سطر فيه خطأ مختلف. المجموعة التي تشرح الخمسة أولًا تفوز. الأخطاء: parent_code غير موجود، "
            "parent_code مطلوب تحت مستوى الخط، criticality ليست A/B/C، قسم غير معروف، تاريخ ليس YYYY-MM-DD.",
            "Preview only – no import. Each row has a different mistake. The first group to explain all five wins. Mistakes: unknown parent_code, "
            "parent_code missing below line level, criticality not A/B/C, unknown department, date not YYYY-MM-DD."),
          L("أين في التطبيق", "Where in the app"), L("الأصول ← استيراد", "Assets › Import"), FILE, "00_practice_find_the_errors.xlsx",
          L(["اختر الملف واضغط معاينة", "اقرأ الأخطاء سطرًا سطرًا", "نزّل تقرير الأخطاء errors.csv", "اشرح لكل خطأ كيف يُصلح – ولا تستورد"],
            ["Choose the file and press Preview", "Read the errors row by row", "Download the error report (errors.csv)", "Explain how to fix each one – do not import"]),
          L("5 أسطر، 5 أخطاء، 0 صحيحة", "5 rows, 5 errors, 0 valid"), colour=RGBColor.from_string("B5472A"))

    K2 = L("الجزء الثاني · الأساس", "Part 2 · The base")
    panel(K2, L("1. المعدات", "1. Equipment"),
          L("الشجرة: خط إنتاج ← وحدة ← مجموعة ← مجموعة فرعية ← مكوّن. كل مستوى تحت الخط يحتاج parent_code. equipment_type يحدد أنماط الأعطال المعروضة.",
            "The tree: production line › unit › assembly › sub-assembly › component. Every level below the line needs a parent_code. equipment_type picks the failure modes offered."),
          L("أين في التطبيق", "Where in the app"), L("الأصول ← استيراد ← تنزيل القالب", "Assets › Import › Download template"), FILE, "01_assets.xlsx",
          L(["افتح القالب وقارن الأعمدة بملف المجموعة", "اختر 01_assets.xlsx، معاينة: 6 أسطر صحيحة", "استيراد",
             "افتح الأصول وابحث عن TRN<رقم المجموعة>-CWS وتصفّح الشجرة"],
            ["Open the template and compare the columns with your file", "Choose 01_assets.xlsx, Preview: 6 valid rows", "Import",
             "Open Assets, search TRN<group>-CWS and browse the tree"]),
          L("منظومة مياه التبريد بمضختها ومحركها وبرجها ومروحتها", "The cooling water system with pump, motor, tower and fan"))
    panel(K2, L("2. قطع الغيار والرصيد الافتتاحي", "2. Spare parts and opening stock"),
          L("qty_on_hand يسجّل رصيدًا افتتاحيًا بسعر unit_price. المخزن يُنشأ إذا كان جديدًا، وفارغ = المخزن الوحيد.",
            "qty_on_hand books an opening stock at unit_price. The warehouse is created if new; blank = the only store."),
          L("أين في التطبيق", "Where in the app"), L("قطع الغيار ← استيراد", "Spare parts › Import"), FILE, "02_spare_parts.xlsx",
          L(["معاينة: 4 قطع صحيحة", "استيراد", "ابحث عن TRN<رقم>-BRG-6312 وراجع الرصيد والموقع (bin)", "لاحظ الحد الأدنى ونقطة إعادة الطلب"],
            ["Preview: 4 valid parts", "Import", "Search TRN<group>-BRG-6312: check stock and bin", "Notice min quantity and reorder point"]),
          L("القطع ظاهرة برصيدها الافتتاحي", "The parts show with their opening stock"))

    K3 = L("الجزء الثالث · الخطط", "Part 3 · The plans")
    panel(K3, L("3. خطط الصيانة الوقائية", "3. PM plans"),
          L("سطر لكل مهمة. مهام نفس المعدة والتكرار والتخصص تصبح خطة واحدة، والخطوات المرقمة (1. … 2. …) تصبح بنود قائمة فحص. "
            "start_date فارغ = توزيع المواعيد الأولى على الدورة الأولى.",
            "One row per task. Tasks of the same asset, frequency and trade become one plan; numbered steps (1. … 2. …) become checklist items. "
            "Blank start_date = first due dates spread over the first cycle."),
          L("أين في التطبيق", "Where in the app"), L("الصيانة الوقائية ← استيراد خطة", "Preventive maintenance › Import plan"), FILE, "03_pm_plans.xlsx",
          L(["معاينة: 4 مهام ← 4 خطط", "استيراد", "افتح خطة المضخة الأسبوعية: البنود، التكرار، الموعد القادم", "لاحظ permit و loto في الخطة الربع سنوية"],
            ["Preview: 4 tasks → 4 plans", "Import", "Open the pump's weekly plan: items, frequency, next date", "Notice permit and LOTO on the quarterly plan"]),
          L("الخطط ظاهرة بمواعيدها القادمة", "The plans show with their next dates"))
    panel(K3, L("4. التزييت", "4. Lubrication"),
          L("كود زيت أو شحم جديد يُنشأ من أول سطر (الاسم، النوع، اللزوجة). route_code يجمع النقاط في مسار واحد.",
            "A new lubricant code is created from its first row (name, type, viscosity). route_code groups the points into one route."),
          L("أين في التطبيق", "Where in the app"), L("التزييت ← استيراد خطة", "Lubrication › Import plan"), FILE, "04_lubrication.xlsx",
          L(["معاينة: 4 نقاط", "استيراد", "افتح المسار TRN<رقم>-LR-CWS: النقاط وترتيبها", "افتح صفحة محرك المضخة ← تبويب التزييت"],
            ["Preview: 4 points", "Import", "Open route TRN<group>-LR-CWS: points and order", "Open the pump motor's page › Lubrication tab"]),
          L("مسار تزييت جديد فيه 4 نقاط", "A new lubrication route with 4 points"))
    panel(K3, L("5. نقاط القياس وحدودها", "5. Measurement points and limits"),
          L("حدود التحذير والإنذار تحدد اللون. priority = critical تضع النقطة في أول قائمة الفني.",
            "Warning and alarm limits decide the colour. priority = critical lists the point first for technicians."),
          L("أين في التطبيق", "Where in the app"), L("مراقبة الحالة ← استيراد خطة", "Condition monitoring › Import plan"), FILE, "05_condition_monitoring.xlsx",
          L(["معاينة: 3 نقاط (اهتزاز، حرارة، تيار)", "استيراد", "ابحث عن TRN<رقم>-VIB-P1-DE وراجع الحدود 4.5 / 7.1 mm/s", "لاحظ جولة القياس التي أُنشئت"],
            ["Preview: 3 points (vibration, temperature, current)", "Import", "Find TRN<group>-VIB-P1-DE: limits 4.5 / 7.1 mm/s", "Notice the PdM round that was created"]),
          L("3 نقاط قياس بحدودها", "3 measurement points with their limits"))
    panel(K3, L("6. القراءات السابقة", "6. Past readings"),
          L("القراءات القديمة تدخل في المنحنى وتأخذ حالة من حدود اليوم، لكنها لا تُطلق تنبيهات. في ملف التدريب: الاهتزاز يرتفع في آخر أسبوعين.",
            "Old readings go into the trend and get a status from today's limits, but raise no alerts. In the kit the vibration rises in the last two weeks."),
          L("أين في التطبيق", "Where in the app"), L("مراقبة الحالة ← استيراد سجل القراءات", "Condition monitoring › Import readings history"), FILE,
          "06_readings_history.xlsx",
          L(["معاينة: 24 قراءة، 3 نقاط، الفترة، عدد التحذيرات", "استيراد", "افتح نقطة الاهتزاز وانظر المنحنى", "سؤال: ماذا يقول المنحنى عن المحمل؟"],
            ["Preview: 24 readings, 3 points, period, how many warnings", "Import", "Open the vibration point and look at the trend", "Question: what does the trend say about the bearing?"]),
          L("منحنى بثماني قراءات وآخرها في التحذير", "A trend of eight readings, the last one in warning"))

    K4 = L("الجزء الرابع · التاريخ والعمل", "Part 4 · History and work")
    panel(K4, L("7. تاريخ أوامر العمل وقطع الغيار", "7. Work order and spare-parts history"),
          L("أوامر عمل النظام القديم تدخل كسجلات مغلقة بعلامة «Migrated». breakdown = yes تُحسب في MTBF و MTTR والإتاحية. "
            "استورد أوامر العمل أولًا، ثم قطع الغيار التي تشير إليها.",
            "Work orders from the old system come in as closed records marked Migrated. breakdown = yes counts in MTBF, MTTR and availability. "
            "Import the work orders first, then the spare parts that point to them."),
          L("أين في التطبيق", "Where in the app"), L("الإدارة ← استيراد", "Administration › Import"), FILE, "07_work_order_history.xlsx\n08_spare_parts_history.xlsx",
          L(["«استيراد سجل أوامر العمل»: معاينة ثم استيراد الملف 07", "«استيراد سجل قطع الغيار»: معاينة ثم استيراد الملف 08",
             "سطر بدون part_code يُقبل بالوصف (قطعة ليست في القائمة)", "افتح صفحة المضخة ← التاريخ"],
            ["\"Import work-order history\": Preview then Import file 07", "\"Import spare-parts history\": Preview then Import file 08",
             "A row without part_code is accepted with its description (item not in the list)", "Open the pump's page › History"]),
          L("3 أوامر عمل قديمة على المعدات، ومعها القطع", "3 old work orders on the equipment, with their parts"))
    panel(K4, L("8. خطة العمل (أوامر عمل جديدة)", "8. Work plan (new work orders)"),
          L("سطر لكل أمر عمل لفريقك. assign_to بالبريد أو الرقم الوظيفي. pm_plan_code يطلق موعد صيانة وقائية منتظرًا بدل عمل جديد.",
            "One row per work order for your team. assign_to by e-mail or employee number. pm_plan_code releases a waiting PM occurrence instead of a new job."),
          L("أين في التطبيق", "Where in the app"), L("أوامر العمل ← استيراد", "Work orders › Import"), FILE, "09_work_orders.xlsx",
          L(["معاينة: 2 أوامر عمل", "استيراد", "افتح أوامر العمل الجديدة: الموعد، الساعات المقدرة، الفني", "سجّل الدخول بحساب tech1 وابحث عنها في «أعمالي»"],
            ["Preview: 2 work orders", "Import", "Open the new work orders: dates, estimated hours, technician", "Sign in as tech1 and find them in \"My work\""]),
          L("أمرا عمل مسندان للفنيين", "Two work orders assigned to technicians"))
    panel(K4, L("9. خطة الإيقاف (Shutdown)", "9. Shutdown plan"),
          L("كود إيقاف جديد يُنشأ من اسمه وبدايته ونهايته. الحزم المسبقة (predecessors) تبني التسلسل، ويُعاد حساب المسار الحرج. create_wo = yes ينشئ أمر عمل للحزمة.",
            "A new shutdown code creates the shutdown from its name, start and end. predecessors build the sequence and the critical path is recalculated. "
            "create_wo = yes makes a work order for the package."),
          L("أين في التطبيق", "Where in the app"), L("التوقفات المخططة ← استيراد", "Shutdowns › Import"), FILE, "10_shutdown_plan.xlsx",
          L(["معاينة: 4 حزم", "استيراد", "افتح الإيقاف TRN<رقم>-SD: الحزم، التسلسل، الجاهزية (المواد، التصريح، العزل)", "لاحظ أوامر العمل التي أُنشئت للحزمتين"],
            ["Preview: 4 packages", "Import", "Open shutdown TRN<group>-SD: packages, sequence, readiness (material, permit, LOTO)", "Notice the work orders made for two packages"]),
          L("إيقاف بأربع حزم ومسار حرج", "A shutdown with four packages and a critical path"))
    panel(K4, L("10. المستخدمون وجدول المناوبات", "10. Users and the roster"),
          L("المستخدمون: الملف 11 جاهز. جدول المناوبات: القالب يُنزّل من التطبيق لأنه يحتوي أسماء المصنع ورموز وردياته.",
            "Users: file 11 is ready. Roster: the template comes from the app, because it holds the plant's names and shift codes."),
          L("أين في التطبيق", "Where in the app"), L("الإدارة ← المستخدمون؛ المناوبات والتسليم ← استيراد جدول الورديات", "Administration › Users; Shifts & handover › Import roster"),
          FILE, L("11_users.xlsx\nقالب الجدول من التطبيق", "11_users.xlsx\nroster template from the app"),
          L(["استيراد المستخدمين: معاينة ثم استيراد، ثم «حفظ كلمات المرور (CSV)»", "الجدول: من / إلى الأسبوع القادم، «تنزيل قالب الجدول»",
             "اختر ورديات للمستخدمين الثلاثة الجدد من القوائم", "معاينة ثم استيراد، وافتح تبويب جدول المناوبات"],
            ["Users: Preview, Import, then \"Save passwords (CSV)\"", "Roster: From / To next week, \"Download roster template\"",
             "Pick shifts for your three new users from the drop-downs", "Preview, Import, then open the Roster tab"]),
          L("المستخدمون الجدد لهم ورديات في الجدول", "The new users have shifts in the roster"))

    K5 = L("الجزء الخامس · بعد الاستيراد وتهيئة البيانات", "Part 5 · After import; data onboarding")
    panel(K5, L("11. التحقق وملصقات QR", "11. Checks and QR labels"),
          L("بعد الاستيراد: نتحقق من الشجرة والخطط، ثم نطبع ملصقات QR للمعدات الجديدة. ورقة A4 فيها 24 ملصقًا (3 × 8، 70 × 37 مم). "
            "أول مرة: اطبع على ورق عادي بالحجم الفعلي 100% وقارن.",
            "After import: check the tree and plans, then print QR labels for the new equipment. An A4 sheet has 24 labels (3 × 8, 70 × 37 mm). "
            "First time: print on plain paper at actual size 100% and compare."),
          L("أين في التطبيق", "Where in the app"), L("الأصول ← طباعة ملصقات QR", "Assets › Print QR labels"), L("المعدة", "Equipment"), "TRN<n>-CWS",
          L(["«المعدة وكل ما تحتها»: اختر TRN<رقم>-CWS", "تنزيل PDF وافتحه: الكود والاسم والموقع على كل ملصق",
             "امسح ملصقًا من الشاشة بالهاتف من «مسح QR»", "راجع: «بانتظار الإطلاق» وAuto / Manual قبل بدء التشغيل الفعلي"],
            ["\"Asset and everything below it\": choose TRN<group>-CWS", "Download the PDF: code, name and location on each label",
             "Scan a label from the screen with the phone (Scan QR)", "Review \"Waiting for release\" and Auto / Manual before going live"]),
          L("ملصق ممسوح يفتح المعدة الصحيحة", "A scanned label opens the right equipment"))
    panel(K5, L("12. خطط موجودة: تصدير واستبدال", "12. Existing plans: export and replace"),
          L("لتعديل خطط كثيرة: صدّر الخطط إلى Excel، عدّل، ثم استورد مع خيار «استبدال الخطط الحالية للمعدات في هذا الملف». "
            "الخطط الحالية لتلك المعدات تُحذف (أو تُعطّل إن كان لها تاريخ)، والمعدات غير الموجودة في الملف لا تُمس.",
            "To change many plans: export them to Excel, edit, then import with \"Replace existing plans of the equipment in this file\". "
            "The current plans of those assets are removed (or deactivated when they have history); equipment not in the file is not touched."),
          L("أين في التطبيق", "Where in the app"), L("الصيانة الوقائية / التزييت / مراقبة الحالة", "Preventive maintenance / Lubrication / Condition monitoring"),
          FILE, "03_pm_plans.xlsx",
          L(["«تصدير الخطط (Excel)» وانظر الأعمدة", "غيّر في الملف 03 مدة مهمة (duration_min)", "استيراد خطة مع خيار الاستبدال: المعاينة تقول كم خطة ستُحذف أو تُعطّل",
             "استيراد، وراجع الخطة"],
            ["\"Export plans (Excel)\" and look at the columns", "In file 03, change a task's duration_min", "Import plan with Replace: the preview says how many plans are deleted or deactivated",
             "Import and check the plan"]),
          L("الخطة محدّثة بدون تكرار", "The plan is updated, not doubled"))
    panel(K5, L("13. أرسل بياناتك إلى PlantPulse (تهيئة البيانات)", "13. Send your data to PlantPulse (data onboarding)"),
          L("للمصنع الحقيقي: البيانات بأي شكل (Excel، CSV، PDF، Word، صور جداول) حتى 20 ملفًا و50 ميجابايت. PlantPulse يجهّز ملفات الاستيراد، "
            "وأنتم تعاينون وتستوردون بأنفسكم: لا يُدخل شيء بدونكم. في النظام التجريبي نشاهد الشاشة فقط.",
            "For the real plant: data in any shape (Excel, CSV, PDF, Word, photos of tables), up to 20 files and 50 MB. PlantPulse prepares the import files; "
            "you preview and import them yourselves – nothing goes in without you. In the demo we only look at the screen."),
          L("أين في التطبيق", "Where in the app"), L("الإدارة ← تهيئة البيانات", "Administration › Data onboarding"), L("من ينفّذ", "Who"),
          L("مسؤول النظام في المصنع", "The plant's administrator"),
          L(["«طلب جديد»: ماذا تحتوي الملفات، الملفات، ملاحظة، ثم الإرسال", "«السماح لدعم PlantPulse بالدخول (14 يومًا)»: يرى تهيئة البيانات فقط",
             "عند «جاهز للمراجعة»: الملفات المجهزة بالترتيب، معاينة لكل ملف", "«استيراد الكل بالترتيب»؛ ينتهي دخول الدعم تلقائيًا"],
            ["\"New request\": what the files hold, the files, a note, then Send", "\"Let PlantPulse support in (14 days)\": it sees Data onboarding only",
             "At \"Ready for review\": the prepared files in order, Preview each", "\"Import all, in order\"; support access ends by itself"]),
          L("احذفوا ما لا يلزم (الرواتب، الهواتف الشخصية)", "Leave out what is not needed (salaries, personal phone numbers)"), colour=NAVY)

    bullets_slide(L("الختام", "Wrap-up"), L("مراجعة سريعة", "Quick review"),
                  L("أسئلة للقاعة؛ من يجيب يعرضها على الشاشة.", "Questions to the room; whoever answers shows it on screen."),
                  L(["ما الخطوات الخمس لكل استيراد؟", "لماذا لم يُحفظ أي سطر عندما كان في الملف خطأ واحد؟", "لماذا نستورد المعدات أولًا؟",
                     "ما الفرق بين تاريخ أوامر العمل وخطة العمل؟", "كيف أعدّل 200 خطة صيانة وقائية مرة واحدة؟", "كيف أرسل بياناتي القديمة إلى PlantPulse؟"],
                    ["What are the five steps of every import?", "Why was nothing saved when one row had an error?", "Why do we import equipment first?",
                     "What is the difference between work order history and a work plan?", "How do I change 200 PM plans at once?",
                     "How do I send my old data to PlantPulse?"]))

sl = slide(L("شكرًا لكم", "Thank you"), L("الخطوة التالية: نظامكم أنتم", "Next step: your own system"),
           L("اختم بما يحدث بعد التدريب.", "Close with what happens after the training."), dark=True)
text(sl, M, Inches(1.95), W - 2 * M, Inches(3.5), L(
    ["ما فعلتموه اليوم هو نفس الخطوات في نظامكم، بنفس الشاشات.", "النظام التجريبي متاح دائمًا للتدرّب، ويعود إلى حالته الأصلية كل ليلة.",
     "الموقع: plantpulse-cmms.com · للتواصل: sales@plantpulse-cmms.com"],
    ["What you did today is the same steps in your own system, on the same screens.", "The demo is always there to practise and goes back to its original state every night.",
     "Website: plantpulse-cmms.com · Contact: sales@plantpulse-cmms.com"]), 22, color=WHITE, bullets=True)

prs.save(OUT)
print("ok", N[0], "slides")
