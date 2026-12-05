"""PlantPulse – hands-on training: the trainees do every step live on their phones in the public demo, each one holding
a role. QR codes of demo equipment are on the slides; trainees scan them with the app's own scanner (Scan QR page).
Arabic (right to left) and English from the same slides, so both always have the same parts and steps. Same look as
the other training decks (helpers of build_whatsnew_deck_ar.py / build_whatsnew_deck.py). argv: out.pptx ar|en

The demo's QR tokens are stable (backend/app/demo_qr.py): the same equipment has the same code after every nightly
reset, so stable_token() below must stay the same as there. No passwords on the slides: the trainer reads the demo
password from the "Try the demo" e-mail and says it in the room."""

import hashlib
import os
import sys
import tempfile

import qrcode

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
AR = (sys.argv[2] if len(sys.argv) > 2 else "ar") == "ar"
_src = open(os.path.join(HERE, "build_whatsnew_deck_ar.py" if AR else "build_whatsnew_deck.py"), encoding="utf-8").read()
_src = _src[: _src.index("# 1 cover")]
_src = _src.replace("PlantPulse · ما الجديد · نوفمبر 2026", "PlantPulse · تدريب تفاعلي على الهاتف · ديسمبر 2026").replace(
    "PlantPulse · What is new · November 2026", "PlantPulse · Hands-on training on the phone · December 2026")
sys.argv = [sys.argv[0], OUT]
exec(_src)  # noqa: S102 – helpers: prs, slide, text, rect, card, picture, colours, M, W, H, N (Arabic: mx, rtl)

if not AR:

    def card(sl, x, y, w, h, title, body, fill=WHITE, accent=TEAL, tsize=18, bsize=14):  # noqa: F811
        """As the Arabic card: several lines become bullets (the English helper prints them as one block)."""
        rect(sl, x, y, w, h, fill)
        rect(sl, x, y, Inches(0.09), h, accent, shape=MSO_SHAPE.RECTANGLE)
        text(sl, x + Inches(0.25), y + Inches(0.15), w - Inches(0.4), Inches(0.5), title, tsize, True, NAVY)
        lines = [ln.lstrip("• ").strip() for ln in body.split("\n")] if "\n" in body else body
        text(sl, x + Inches(0.25), y + Inches(0.62), w - Inches(0.4), h - Inches(0.7), lines, bsize, color=INK2, bullets="\n" in body)


QRDIR = tempfile.mkdtemp(prefix="pp-qr-")
PLAY = "https://play.google.com/store/apps/details?id=io.plantpulse.app"
SITE = "https://plantpulse-cmms.com/#try"


def L(ar, en):
    """The text in the deck's language."""
    return ar if AR else en


def stable_token(kind: str, plant_code: str, code: str) -> str:
    """Same as backend/app/demo_qr.py."""
    return hashlib.sha256(f"plantpulse-demo:{kind}:{plant_code}:{code}".encode()).hexdigest()[:24]


def qr_png(payload: str, name: str) -> str:
    path = os.path.join(QRDIR, name + ".png")
    q = qrcode.QRCode(border=2, box_size=12, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(payload)
    q.make(fit=True)
    q.make_image(fill_color="black", back_color="white").save(path)
    return path


def qr(sl, payload, name, x, y, size, caption=None):
    """A QR code on a white card (x from the reading side, as all the helpers)."""
    pad = Inches(0.15)
    rect(sl, x, y, size + 2 * pad, size + 2 * pad + (Inches(0.45) if caption else 0), WHITE, line=RGBColor.from_string("D0D7D9"))
    picture(sl, qr_png(payload, name), x + pad, y + pad, w=size)
    if caption:
        text(sl, x, y + size + pad + Inches(0.05), size + 2 * pad, Inches(0.4), caption, 13, True, NAVY, align=PP_ALIGN.CENTER)


def bullets_slide(kicker, title, notes, lines, size=20, dark=False):
    sl = slide(kicker, title, notes, dark=dark)
    text(sl, M, Inches(1.9), W - 2 * M, Inches(4.9), lines, size, color=WHITE if dark else NAVY, bullets=True)
    return sl


def cards(kicker, title, notes, items, cols=None, h=Inches(4.6), bsize=15, dark=False):
    sl = slide(kicker, title, notes, dark=dark)
    n = len(items)
    cols = cols or n
    rows = (n + cols - 1) // cols
    gap = Inches(0.25)
    cw = (W - 2 * M - gap * (cols - 1)) / cols
    ch = (h - gap * (rows - 1)) / rows
    for i, it in enumerate(items):
        acc = it[2] if len(it) > 2 else TEAL
        card(sl, M + (cw + gap) * (i % cols), Inches(1.9) + (ch + gap) * (i // cols), cw, ch, it[0], it[1], accent=acc, bsize=bsize)
    return sl


def table(sl, rows, widths, y, size=13):
    if AR:
        rows = [list(reversed(r)) for r in rows]
        widths = list(reversed(widths))
    total = sum(widths)
    x = W - M - Inches(total) if AR else M
    t = sl.shapes.add_table(len(rows), len(rows[0]), x, y, Inches(total), Inches(0.42) * len(rows)).table
    for j, wd in enumerate(widths):
        t.columns[j].width = Inches(wd)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j)
            c.text = v
            c.fill.solid()
            c.fill.fore_color.rgb = TEAL if i == 0 else (WHITE if i % 2 else RGBColor.from_string("EEF4F6"))
            for p in c.text_frame.paragraphs:
                if AR:
                    rtl(p)  # noqa: F821 – from the Arabic helpers
                for run in p.runs:
                    run.font.size, run.font.name, run.font.bold = Pt(size), FONT, i == 0
                    run.font.color.rgb = WHITE if i == 0 else NAVY


def flow(sl, steps, y, size=13):
    """Boxes in reading order (Arabic: the first step on the right)."""
    n = len(steps)
    gap = Inches(0.12)
    bw = (W - 2 * M - gap * (n - 1)) / n
    for i, s in enumerate(steps):
        rect(sl, M + (bw + gap) * i, y, bw, Inches(1.05), TEAL if i < n - 1 else NAVY)
        text(sl, M + (bw + gap) * i + Inches(0.06), y + Inches(0.1), bw - Inches(0.12), Inches(0.9), s, size, True, WHITE, align=PP_ALIGN.CENTER)


def step(kicker, title, notes, who, account, do, check, colour=TEAL):
    """One live step: who does it (role and demo account), what to do on the phone, what everyone checks."""
    sl = slide(kicker, title, notes)
    rect(sl, M, Inches(1.85), Inches(3.6), Inches(4.9), colour)
    text(sl, M + Inches(0.2), Inches(2.05), Inches(3.2), Inches(0.5), L("من ينفّذ؟", "Who does it?"), 16, True, AMBER)
    text(sl, M + Inches(0.2), Inches(2.6), Inches(3.2), Inches(1.4), who, 24, True, WHITE)
    text(sl, M + Inches(0.2), Inches(4.2), Inches(3.2), Inches(0.5), L("الحساب", "Account"), 14, True, AMBER)
    text(sl, M + Inches(0.2), Inches(4.65), Inches(3.2), Inches(1.6), account, 15, False, WHITE)
    x2 = M + Inches(3.9)
    w2 = W - M - x2
    card(sl, x2, Inches(1.85), w2, Inches(3.3), L("ماذا يفعل على الهاتف", "What to do on the phone"), "\n".join(do), bsize=16)
    card(sl, x2, Inches(5.35), w2, Inches(1.4), L("يتحقق الجميع من", "Everyone checks"), check, accent=AMBER, bsize=15)
    return sl


def station(no, code, name, notes, tasks, who):
    """A tour station: the machine's QR code (read with the app's scanner) and the tasks there."""
    sl = slide(L(f"الجزء الرابع · جولة في المصنع · المحطة {no}", f"Part 4 · Plant tour · Station {no}"), name, notes)
    size = Inches(3.9)
    qr(sl, f"cmms:asset:{stable_token('asset', 'DMO', code)}", code, M, Inches(1.8), size, code)
    x2 = M + size + Inches(0.6)
    w2 = W - M - x2
    card(sl, x2, Inches(1.85), w2, Inches(3.55), L("المهام عند هذه المعدة", "Tasks at this equipment"), "\n".join(tasks), bsize=16)
    card(sl, x2, Inches(5.6), w2, Inches(1.15), L("من ينفّذ", "Who"), who, accent=AMBER, bsize=15)
    return sl


ACC = {
    "prod": "production@demo.example.com",
    "tech": "tech1@demo.example.com · tech2@demo.example.com",
    "tech3": "tech3@demo.example.com",
    "msup": "mech.sup@demo.example.com",
    "esup": "elec.sup@demo.example.com",
    "plan": "planner@demo.example.com",
    "eng": "engineer@demo.example.com",
    "rel": "reliability@demo.example.com",
    "mgr": "manager@demo.example.com",
    "store": "store@demo.example.com",
    "view": "viewer@demo.example.com",
}

# ===================================================================================================================== 1 cover
sl = slide("", "", L("رحّب بالمتدربين. هذا التدريب عملي بالكامل: كل متدرب يمسك هاتفه وينفّذ الخطوات بنفسه في النظام التجريبي العام. "
                     "البيانات عيّنات فقط، ويعود النظام التجريبي إلى حالته الأصلية كل ليلة، فلا خوف من الخطأ.",
                     "Welcome the trainees. This training is fully hands-on: every trainee holds a phone and does the steps in the public "
                     "demo. The data are samples only and the demo goes back to its original state every night, so mistakes do no harm."), dark=True)
text(sl, M, Inches(1.9), Inches(11.5), Inches(1.2), "PlantPulse", 60, True, WHITE)
text(sl, M, Inches(3.05), Inches(11.5), Inches(0.8), L("تدريب تفاعلي: نفّذ كل خطوة بنفسك على هاتفك", "Hands-on training: do every step yourself on your phone"),
     32, False, AMBER)
text(sl, M, Inches(4.0), Inches(11.5), Inches(1.4), L(
    "من بلاغ العطل إلى أمر العمل وإغلاقه، ثم تحليل السبب الجذري، ثم جولة في المصنع بأكواد QR، "
    "وكل متدرب يؤدي دوره الحقيقي: فني، مشرف، مخطط، مهندس، مدير",
    "From a reported breakdown to a closed work order, then a root cause analysis, then a plant tour with QR codes – "
    "every trainee in a real role: technician, supervisor, planner, engineer, manager"), 20, color=RGBColor.from_string("DCE6E8"))
text(sl, M, Inches(5.9), Inches(11.5), Inches(0.5), L("إدارة الصيانة للمنشآت الصناعية · نحو 3 ساعات · النظام التجريبي العام (بيانات عيّنات)",
                                                     "Maintenance management for industrial plants · about 3 hours · public demo (sample data)"), 14,
     color=RGBColor.from_string("9FB3B8"))

# 2 how it works
bullets_slide(L("قبل أن نبدأ", "Before we start"), L("كيف يعمل هذا التدريب؟", "How this training works"),
              L("اشرح القواعد ببساطة. وزّع الأدوار قبل البدء (شريحة الأدوار). اطلب من الجميع شحن الهواتف وتشغيل الإنترنت. "
                "لا تكتب كلمة المرور على السبورة إن كانت الغرفة مصوّرة؛ اقرأها من رسالة النظام التجريبي.",
                "Explain the rules simply. Hand out the roles before starting (roles slide). Ask everyone to charge their phones and switch on "
                "mobile data or Wi-Fi. Do not write the password on a board that is filmed; read it from the demo e-mail."),
              L(["كل متدرب يمسك هاتفه، وكل خطوة ينفّذها صاحب الدور المسؤول عنها، ويتابع الباقون النتيجة على هواتفهم.",
                 "نعمل في النظام التجريبي العام: بيانات عيّنات لمصنع افتراضي، ويعود إلى حالته الأصلية كل ليلة.",
                 "أكواد QR في الشرائح تُقرأ من داخل التطبيق (صفحة «مسح QR»)، وليس من كاميرا الهاتف العادية.",
                 "إذا ظهرت رسالة غير متوقعة يرجى رفع اليد؛ نحلّها معًا، فهذا جزء من التعلّم.",
                 "يرجى كتابة البريد وكلمة المرور بعناية: محاولات الدخول الخاطئة الكثيرة من نفس الشبكة توقف الدخول مؤقتًا."],
                ["Everyone holds a phone. Each step is done by the trainee holding that role; the others follow the result on their phones.",
                 "We work in the public demo: sample data of an imaginary plant, put back to its original state every night.",
                 "The QR codes on the slides are read inside the app (Scan QR page), not with the phone's normal camera.",
                 "If an unexpected message appears, please raise your hand; we solve it together – that is part of learning.",
                 "Please type the e-mail and password carefully: many wrong sign-ins from the same network block sign-in for a while."]))

# 3 agenda
sl = slide(L("خطة اليوم", "Today's plan"), L("ستة أجزاء، نحو 3 ساعات", "Six parts, about 3 hours"),
           L("التوقيت تقريبي. الاستراحة بعد الجزء الثالث. إذا تأخر الجزء الثاني فاختصر الجزء الخامس.",
             "Times are approximate. The break is after part 3. If part 2 runs late, shorten part 5."))
table(sl, L([["الجزء", "المحتوى", "المدة"],
             ["1. التجهيز", "تثبيت التطبيق من Google Play، طلب دخول النظام التجريبي، الدخول بالدور", "20 دقيقة"],
             ["2. من البلاغ إلى الإغلاق", "بلاغ عطل حقيقي بكود QR، ثم أمر عمل بكل مراحله حتى الإغلاق", "50 دقيقة"],
             ["3. تحليل السبب الجذري", "تحليل RCA على نفس العطل: الفريق، 5W1H، عظمة السمكة، 5 لماذا، الإجراءات", "35 دقيقة"],
             ["استراحة", "", "15 دقيقة"],
             ["4. جولة في المصنع", "خمس محطات بأكواد QR: قراءات، تزييت، عدادات، صيانة وقائية", "35 دقيقة"],
             ["5. التخطيط والمخزن والمؤشرات", "الجدول الأسبوعي، قطع الغيار، مؤشرات الأداء", "20 دقيقة"],
             ["6. الختام", "مراجعة سريعة وأسئلة", "10 دقائق"]],
            [["Part", "Contents", "Time"],
             ["1. Setup", "Install the app from Google Play, request demo access, sign in with your role", "20 min"],
             ["2. Request to closure", "A real breakdown reported with a QR code, then a work order through every step to closure", "50 min"],
             ["3. Root cause analysis", "RCA on the same breakdown: team, 5W1H, fishbone, 5 Whys, actions", "35 min"],
             ["Break", "", "15 min"],
             ["4. Plant tour", "Five QR stations: readings, lubrication, meters, preventive maintenance", "35 min"],
             ["5. Planning, stores, KPIs", "Weekly schedule, spare parts, KPIs", "20 min"],
             ["6. Wrap-up", "Quick review and questions", "10 min"]]),
      [3.0, 6.9, 2.2], Inches(1.9), 15)

# 4 roles
sl = slide(L("الأدوار", "Roles"), L("كل متدرب يأخذ دورًا ويدخل بحسابه", "Everyone takes a role and signs in with its account"),
           L("وزّع الأدوار حسب وظائف المتدربين الحقيقية إن أمكن. يمكن أن يشترك أكثر من متدرب في نفس الحساب. "
             "كلمة المرور واحدة لكل الحسابات، وتصل في رسالة «جرّب النظام التجريبي»؛ اقرأها بصوتك ولا تضعها في الشرائح.",
             "Give the roles by the trainees' real jobs where possible. Several trainees can share one account. "
             "All accounts have the same password, which comes in the \"Try the demo\" e-mail; say it aloud, never put it on a slide."))
table(sl, L([["الدور", "الحساب", "دوره في التدريب"],
             ["مستخدم الإنتاج", ACC["prod"], "يبلّغ عن العطل من الماكينة"],
             ["فني ميكانيكا", ACC["tech"], "ينفّذ أمر العمل، القراءات، التزييت"],
             ["فني كهرباء", ACC["tech3"], "قراءات المحركات والتيار"],
             ["مشرف ميكانيكا", ACC["msup"], "يقبل البلاغ، تصريح العمل، المراجعة والإغلاق"],
             ["مشرف كهرباء", ACC["esup"], "يتابع أعمال الكهرباء"],
             ["مخطط الصيانة", ACC["plan"], "التخطيط، الحجز، الإسناد، الجدول الأسبوعي"],
             ["مهندس", ACC["eng"], "يطلب تحليل السبب الجذري ويشارك في الفريق"],
             ["مهندس الاعتمادية", ACC["rel"], "قائد فريق تحليل السبب الجذري"],
             ["مدير الصيانة", ACC["mgr"], "الاعتماد، قرار التحليل، المؤشرات"],
             ["أمين المخزن", ACC["store"], "صرف قطع الغيار المحجوزة"],
             ["مدير المصنع (عرض فقط)", ACC["view"], "يتابع المؤشرات واللوحات"]],
            [["Role", "Account", "Job in the training"],
             ["Production user", ACC["prod"], "Reports the breakdown at the machine"],
             ["Mechanical technician", ACC["tech"], "Carries out the work order, readings, lubrication"],
             ["Electrical technician", ACC["tech3"], "Motor and current readings"],
             ["Mechanical supervisor", ACC["msup"], "Accepts the request, permit, review and closure"],
             ["Electrical supervisor", ACC["esup"], "Follows the electrical work"],
             ["Maintenance planner", ACC["plan"], "Planning, reservation, assignment, weekly schedule"],
             ["Engineer", ACC["eng"], "Requests the root cause analysis, team member"],
             ["Reliability engineer", ACC["rel"], "Leads the RCA team"],
             ["Maintenance manager", ACC["mgr"], "Approval, RCA decision, KPIs"],
             ["Storekeeper", ACC["store"], "Issues the reserved spare parts"],
             ["Plant director (view only)", ACC["view"], "Follows KPIs and dashboards"]]),
      [3.0, 4.9, 4.2], Inches(1.75), 12)

# ===================================================================================================================== part 1
K1 = L("الجزء الأول · التجهيز", "Part 1 · Setup")
sl = slide(K1, L("ثبّت التطبيق واطلب دخول النظام التجريبي", "Install the app and request demo access"),
           L("اترك دقيقتين للتثبيت. نموذج «جرّب النظام التجريبي» يقبل عددًا محدودًا من الطلبات من نفس الشبكة في الساعة، "
             "لذلك يكفي أن يرسله متدرب أو اثنان أمام الجميع، والمدرّب أرسله مسبقًا. الرسالة تصل فورًا وفيها العنوان والحسابات وكلمة المرور.",
             "Allow two minutes for the install. The \"Try the demo\" form accepts only a few requests per hour from the same network, "
             "so one or two trainees send it in front of everyone; the trainer has sent it beforehand. The e-mail arrives at once with "
             "the address, the accounts and the password."))
size = Inches(2.7)
qr(sl, PLAY, "play", M, Inches(1.85), size, L("PlantPulse على Google Play", "PlantPulse on Google Play"))
qr(sl, SITE, "site", M + size + Inches(0.6), Inches(1.85), size, L("طلب دخول النظام التجريبي", "Request demo access"))
x2 = M + 2 * size + Inches(1.3)
card(sl, x2, Inches(1.85), W - M - x2, Inches(4.9), L("الخطوات", "Steps"), "\n".join(L([
    "امسح الكود الأول بكاميرا الهاتف وثبّت تطبيق PlantPulse",
    "امسح الكود الثاني واملأ نموذج «جرّب النظام التجريبي» (متدرب أو اثنان)",
    "افتح التطبيق واكتب رمز الشركة: demo",
    "ادخل بحساب دورك وكلمة المرور التي يقرؤها المدرّب",
    "غيّر اللغة إلى العربية من القائمة إن لزم"], [
    "Scan the first code with the phone camera and install the PlantPulse app",
    "Scan the second code and fill in the \"Try the demo\" form (one or two trainees)",
    "Open the app and type the company code: demo",
    "Sign in with your role's account and the password the trainer reads out",
    "Change the language from the menu if needed"])), bsize=16)

bullets_slide(K1, L("جولة سريعة في التطبيق (كلٌّ بدوره)", "A quick look around the app (each in their role)"),
              L("اطلب من كل مجموعة أن تقارن شاشتها الرئيسية بشاشة مجموعة أخرى: كل دور يرى ما يخصه فقط. هذا يمهّد لفكرة الصلاحيات.",
                "Ask each group to compare its home screen with another group's: every role sees only what is theirs. This introduces permissions."),
              L(["الشاشة الرئيسية: ما الذي ينتظرني اليوم؟ لاحظ أن كل دور يرى شاشة مختلفة.",
                 "«أعمالي»: أوامر العمل المسندة إليّ.",
                 "البحث برقم المعدة أو اسمها أو اسم المنطقة.",
                 "صفحة «مسح QR»: هنا نقرأ أكواد QR طوال التدريب.",
                 "سؤال للجميع: ما الذي يراه الفني ولا يراه مستخدم الإنتاج؟"],
                ["Home: what is waiting for me today? Notice that every role sees a different screen.",
                 "\"My work\": the work orders assigned to me.",
                 "Search by equipment number, name or area name.",
                 "\"Scan QR\" page: this is where we read the QR codes all through the training.",
                 "Question for everyone: what does the technician see that the production user does not?"]))

# ===================================================================================================================== part 2
K2 = L("الجزء الثاني · من البلاغ إلى الإغلاق", "Part 2 · From request to closure")
sl = slide(K2, L("السيناريو: اهتزاز وصوت عالٍ في طاحونة الطحن", "The scenario: the grinding mill is vibrating"),
           L("هذا العطل هو محور الجزءين الثاني والثالث. مستخدم الإنتاج يمسح الكود ويبلّغ. الباقون يمسحون الكود أيضًا ليروا صفحة المعدة: "
             "التاريخ، نقاط القياس، التزييت.",
             "This breakdown runs through parts 2 and 3. The production user scans the code and reports it. The others scan it too "
             "to see the equipment page: history, measurement points, lubrication."))
size = Inches(3.9)
qr(sl, f"cmms:asset:{stable_token('asset', 'DMO', 'L2-MILL')}", "L2-MILL", M, Inches(1.8), size, "L2-MILL · Grinding Mill")
x2 = M + size + Inches(0.6)
card(sl, x2, Inches(1.85), W - M - x2, Inches(4.9), L("ما حدث", "What happened"), "\n".join(L([
    "مشغّل الخط لاحظ صوتًا عاليًا واهتزازًا في طاحونة الطحن (L2-MILL) أثناء التشغيل",
    "الجميع: افتحوا صفحة «مسح QR» في التطبيق وامسحوا هذا الكود",
    "تفتح صفحة المعدة: البيانات، أوامر العمل السابقة، نقاط القياس، التزييت",
    "الآن نتابع العطل خطوة بخطوة حتى الإغلاق، وكل خطوة ينفّذها صاحب دورها"], [
    "The line operator noticed loud noise and vibration on the grinding mill (L2-MILL) while running",
    "Everyone: open the \"Scan QR\" page in the app and scan this code",
    "The equipment page opens: details, past work orders, measurement points, lubrication",
    "Now we follow the breakdown step by step to closure; each step is done by the trainee holding that role"])), bsize=17)

sl = slide(K2, L("رحلة العطل كاملة", "The whole journey of the breakdown"),
           L("اعرض هذه الخريطة قبل البدء، وارجع إليها بعد كل خطوة: أين نحن الآن؟ حالة أمر العمل تظهر في التطبيق ويراها الجميع.",
             "Show this map before starting and come back to it after each step: where are we now? The work order status shows in the app for everyone."))
flow(sl, L(["بلاغ", "قبول البلاغ", "اعتماد", "تخطيط وإسناد", "تصريح وعزل", "صرف قطع الغيار"],
           ["Request", "Accept request", "Approval", "Plan & assign", "Permit & LOTO", "Issue parts"]), Inches(2.0))
flow(sl, L(["تنفيذ وقائمة الفحص", "عمالة وقطع غيار", "إنهاء وأكواد الأعطال", "مراجعة", "إغلاق"],
           ["Start & checklist", "Labor & parts used", "Finish & failure codes", "Review", "Close"]), Inches(3.5))
text(sl, M, Inches(5.0), W - 2 * M, Inches(1.6), L(
    ["في كل خطوة: من ينفّذ، ماذا يفعل على هاتفه، وما الذي يتحقق منه الجميع.",
     "حالات أمر العمل في التطبيق: فرز ← بانتظار الاعتماد ← معتمد ← مخطط ← مجدول ← قيد التنفيذ ← بانتظار المراجعة / الاختبار ← مكتمل ← مغلق فنيًا"],
    ["At every step: who does it, what they do on the phone, and what everyone checks.",
     "Work order statuses in the app: Triage → Awaiting approval → Approved → Planned → Scheduled → In progress → Awaiting review / test → Completed → Closed"]),
     16, color=INK2, bullets=True)

step(K2, L("1. البلاغ عن العطل", "1. Report the breakdown"),
     L("مستخدم الإنتاج يبلّغ من صفحة المعدة. اطلب منه اختيار العَرَض المناسب (ضوضاء/اهتزاز) وكتابة وصف قصير.",
       "The production user reports it from the equipment page. Ask them to choose the right symptom (noise / vibration) and write a short description."),
     L("مستخدم الإنتاج", "Production user"), ACC["prod"],
     L(["يمسح كود الطاحونة من الشريحة السابقة", "يضغط «طلب عمل جديد» في صفحة المعدة", "يختار العَرَض ويكتب وصفًا قصيرًا ويرسل"],
       ["Scans the mill's code on the scenario slide", "Presses \"New work request\" on the equipment page", "Chooses the symptom, writes a short description, sends"]),
     L("ظهور البلاغ الجديد في قائمة البلاغات عند المشرف", "The new request appears in the supervisor's request list"))
step(K2, L("2. قبول البلاغ وتحويله إلى أمر عمل", "2. Accept the request: a work order"),
     L("المشرف يفرز البلاغ: يقبله فيتحول إلى أمر عمل، أو يرفضه مع السبب. اسأل: متى نرفض بلاغًا؟",
       "The supervisor triages the request: accepts it, which creates a work order, or rejects it with a reason. Ask: when do we reject a request?"),
     L("مشرف الميكانيكا", "Mechanical supervisor"), ACC["msup"],
     L(["يفتح البلاغات الجديدة", "يراجع البلاغ ويضغط «قبول وإنشاء أمر عمل»", "يحدد الأولوية ونوع العمل لأمر العمل الناتج"],
       ["Opens the new requests", "Reviews the request and presses \"Accept & create WO\"", "Sets the priority and work type of the new work order"]),
     L("أمر عمل جديد برقم، حالته «فرز»، مرتبط بالبلاغ", "A new numbered work order in \"Triage\", linked to the request"))
step(K2, L("3. الاعتماد", "3. Approval"),
     L("المشرف يرسل أمر العمل للاعتماد، والمدير يعتمده أو يعيده لطلب معلومات. وضّح أن مسار الاعتماد يُضبط حسب المصنع.",
       "The supervisor sends the work order for approval; the manager approves it or returns it for more information. Explain that the approval path is set per plant."),
     L("المشرف ثم مدير الصيانة", "Supervisor, then maintenance manager"), ACC["msup"] + "\n" + ACC["mgr"],
     L(["المشرف: يرسل أمر العمل للاعتماد", "المدير: يفتح أوامر العمل بانتظار الاعتماد", "المدير: يعتمد، أو يعيده مع ملاحظة"],
       ["Supervisor: sends the work order for approval", "Manager: opens the work orders awaiting approval", "Manager: approves, or returns it with a note"]),
     L("الحالة تصبح «معتمد»، وتاريخ الحالات يحفظ من فعل ماذا ومتى", "Status \"Approved\"; the status history keeps who did what and when"))
step(K2, L("4. التخطيط والإسناد", "4. Planning and assignment"),
     L("المخطط يضع الساعات المقدرة، ويضيف بنود قائمة الفحص، ويحجز قطع الغيار، ويسند العمل للفني ويجدوله.",
       "The planner sets the estimated hours, adds checklist items, reserves spare parts, assigns the technician and schedules the job."),
     L("مخطط الصيانة", "Maintenance planner"), ACC["plan"],
     L(["يضع الساعات المقدرة وعدد الأفراد", "يضيف بنود قائمة الفحص (مثل: فحص المحامل، الشد، التزييت)", "يحجز قطعة غيار من المخزن",
        "يسند أمر العمل إلى الفني ويحدد الموعد"],
       ["Sets the estimated hours and number of people", "Adds checklist items (e.g. check bearings, alignment, lubrication)", "Reserves a spare part from the store",
        "Assigns the work order to the technician and sets the date"]),
     L("أمر العمل يظهر في «أعمالي» عند الفني", "The work order appears in the technician's \"My work\""))
step(K2, L("5. تصريح العمل والعزل (LOTO)", "5. Permit and isolation (LOTO)"),
     L("الأمان أولًا: المشرف يوقّع تصريح العمل، والفني يسجّل نقاط العزل قبل البدء. اشرح أن خطوات العزل تُسجّل وتُتحقق ثم تُزال عند الانتهاء.",
       "Safety first: the supervisor signs off the permit and the technician records the isolation points before starting. Explain that isolations are recorded, verified, and removed at the end."),
     L("المشرف والفني", "Supervisor and technician"), ACC["msup"] + "\n" + ACC["tech"],
     L(["المشرف: يوقّع على متطلبات الأمان", "الفني: يسجّل نقاط العزل والأقفال", "يتم التحقق من العزل كما يطلب التطبيق"],
       ["Supervisor: signs off the safety requirements", "Technician: records the isolation points and locks", "The isolation is verified as the app asks"]),
     L("تسجيل العزل في أمر العمل قبل بدء التنفيذ", "Isolation recorded on the work order before work starts"), colour=RGBColor.from_string("B5472A"))
step(K2, L("6. صرف قطع الغيار", "6. Issue the spare parts"),
     L("أمين المخزن يصرف القطعة التي حجزها المخطط على أمر العمل؛ تُسجَّل على المعدة وتخصم من المخزون.",
       "The storekeeper issues the part the planner reserved to the work order; it is booked on the equipment and taken out of stock."),
     L("أمين المخزن", "Storekeeper"), ACC["store"],
     L(["يفتح الحجوزات المفتوحة", "يصرف القطعة المحجوزة لأمر العمل"], ["Opens the open reservations", "Issues the reserved part to the work order"]),
     L("القطعة مسجلة على أمر العمل، والرصيد نقص في المخزون", "The part is on the work order and the stock balance went down"))
step(K2, L("7. التنفيذ: قائمة الفحص والعمالة وقطع الغيار", "7. Carry out: checklist, labor, parts"),
     L("الفني يبدأ العمل ويملأ قائمة الفحص بندًا بندًا، ويسجّل ساعاته والقطع المستخدمة. اطلب من فني آخر أن يتابع نفس أمر العمل على هاتفه ويرى التحديث.",
       "The technician starts the job, fills in the checklist item by item, and records the hours and the parts used. Ask another technician to follow the same work order on their phone and see it update."),
     L("الفني", "Technician"), ACC["tech"],
     L(["يبدأ التنفيذ (الحالة: قيد التنفيذ)", "يعلّم بنود قائمة الفحص ويكتب الملاحظات", "يسجّل ساعات العمل", "يسجّل قطع الغيار المستخدمة"],
       ["Starts the work (status: In progress)", "Ticks the checklist items and writes notes", "Records the labor hours", "Records the spare parts used"]),
     L("ساعات العمل والقطع مسجلة، وقائمة الفحص مكتملة", "Hours and parts recorded, checklist complete"))
step(K2, L("8. الإنهاء وأكواد الأعطال", "8. Finish with failure codes"),
     L("عند الإنهاء يسجّل الفني المشكلة والسبب والعلاج من أكواد الأعطال، ونتيجة الاختبار بعد التشغيل، ثم يزيل العزل. "
       "هذه الأكواد هي ما يغذي تحليل الأعطال والمؤشرات لاحقًا.",
       "At the finish the technician records the problem, cause and remedy from the failure codes and the test result after start-up, then removes the isolation. "
       "These codes feed the failure analysis and the KPIs later."),
     L("الفني", "Technician"), ACC["tech"],
     L(["يسجّل نتيجة الاختبار بعد التشغيل", "يختار المشكلة والسبب والعلاج", "يزيل العزل", "يرسل أمر العمل للمراجعة"],
       ["Records the test result after start-up", "Chooses the problem, cause and remedy", "Removes the isolation", "Sends the work order for review"]),
     L("الحالة «بانتظار المراجعة / الاختبار»", "Status \"Awaiting review / test\""))
step(K2, L("9. المراجعة والإغلاق", "9. Review and close"),
     L("المشرف يراجع: إما يعيده للفني لإعادة العمل، أو يعتمده مكتملًا ثم يغلقه فنيًا. اختم بعرض تاريخ أمر العمل كاملًا.",
       "The supervisor reviews: sends it back to the technician for rework, or accepts it as completed and then closes it. Finish by showing the full work order history."),
     L("مشرف الميكانيكا", "Mechanical supervisor"), ACC["msup"],
     L(["يراجع ما سجله الفني", "يعتمد الإكمال، أو يعيده مع ملاحظة", "يغلق أمر العمل"],
       ["Reviews what the technician recorded", "Accepts it as completed, or returns it with a note", "Closes the work order"]),
     L("الحالة «مغلق فنيًا»، والتاريخ الكامل ظاهر في صفحة الطاحونة", "Status \"Closed\"; the full history shows on the mill's page"), colour=NAVY)

# ===================================================================================================================== part 3
K3 = L("الجزء الثالث · تحليل السبب الجذري", "Part 3 · Root cause analysis")
sl = slide(K3, L("نفس العطل: لماذا حدث؟ وكيف نمنع تكراره؟", "Same breakdown: why did it happen?"),
           L("نكمل على أمر عمل الطاحونة نفسه. اعرض المراحل أولًا. فترة متابعة الفعالية تمتد أسابيع في الواقع، فنعرضها في التدريب دون انتظارها.",
             "We continue on the mill's work order. Show the stages first. The effectiveness check lasts weeks in real life, so we show it in the training without waiting for it."))
flow(sl, L(["طلب التحليل", "قرار المدير", "التحقيق", "الاعتماد", "خطة العمل", "التحقق من الفعالية", "الإغلاق"],
           ["Request RCA", "Manager's decision", "Investigation", "Approval", "Action plan", "Effectiveness check", "Close"]), Inches(2.0))
text(sl, M, Inches(3.5), W - 2 * M, Inches(3.0), L(
    ["قائد الفريق: مهندس الاعتمادية. أعضاء الفريق: المهندس، المشرف، الفني.",
     "التحقيق: 5W1H، الأدلة، مخطط عظمة السمكة، 5 لماذا، الأسباب الجذرية.",
     "كل إجراء في الخطة يمكن تحويله إلى أمر عمل من شاشة التحليل نفسها."],
    ["Team leader: the reliability engineer. Team members: the engineer, the supervisor, the technician.",
     "Investigation: 5W1H, evidence, fishbone diagram, 5 Whys, root causes.",
     "Any action in the plan can be turned into a work order from the RCA screen itself."]), 17, color=INK2, bullets=True)

step(K3, L("1. طلب التحليل من أمر العمل", "1. Request the RCA from the work order"),
     L("المهندس يطلب تحليل السبب الجذري من أمر العمل. يصبح التحليل «بانتظار القرار» من المدير.",
       "The engineer requests a root cause analysis from the work order. The RCA is now \"Waiting for decision\" by the manager."),
     L("المهندس", "Engineer"), ACC["eng"],
     L(["يفتح أمر عمل الطاحونة", "يطلب تحليل السبب الجذري ويكتب السبب"], ["Opens the mill's work order", "Requests a root cause analysis and writes why"]),
     L("تحليل جديد بحالة «بانتظار القرار» في قائمة التحليلات", "A new RCA \"Waiting for decision\" in the RCA list"))
step(K3, L("2. قرار المدير والفريق", "2. The manager's decision and the team"),
     L("المدير يقرر: يبدأ التحليل، أو «غير مطلوب» مع السبب. عند البدء يختار القائد والفريق.",
       "The manager decides: start the analysis, or \"not required\" with a reason. On starting, the manager chooses the leader and the team."),
     L("مدير الصيانة", "Maintenance manager"), ACC["mgr"],
     L(["يفتح التحليلات بانتظار القرار", "يبدأ التحليل ويختار مهندس الاعتمادية قائدًا", "يضيف أعضاء الفريق"],
       ["Opens the RCAs waiting for decision", "Starts the analysis with the reliability engineer as leader", "Adds the team members"]),
     L("الحالة «قيد التحقيق»، والقائد يرى التحليل عنده", "Status \"Investigation\"; the leader sees the RCA"))
step(K3, L("3. التحقيق", "3. Investigation"),
     L("القائد يملأ التحقيق والفريق يشارك بالأفكار. خذ اقتراحات القاعة لعظمة السمكة و5 لماذا، واكتبها حيًّا.",
       "The leader fills in the investigation and the team adds ideas. Take the room's ideas for the fishbone and the 5 Whys and type them live."),
     L("مهندس الاعتمادية والفريق", "Reliability engineer and team"), ACC["rel"] + "\n" + ACC["eng"],
     L(["5W1H: ماذا، أين، متى، من، لماذا، كيف", "الأدلة: صور، قراءات الاهتزاز السابقة", "عظمة السمكة: الإنسان، الآلة، الطريقة، المواد، القياس، البيئة",
        "5 لماذا حتى السبب الجذري، ثم تسجيل الأسباب الجذرية"],
       ["5W1H: what, where, when, who, why, how", "Evidence: photos, earlier vibration readings", "Fishbone: man, machine, method, material, measurement, environment",
        "5 Whys down to the root cause, then record the root causes"]),
     L("التحقيق مكتمل وفيه سبب جذري واحد على الأقل", "The investigation is complete with at least one root cause"))
step(K3, L("4. خطة العمل والاعتماد", "4. Action plan and approval"),
     L("القائد يضيف الإجراءات ويحوّل أحدها إلى أمر عمل، ثم يرسل التحليل للاعتماد. المدير يعتمد أو يعيده.",
       "The leader adds the actions, turns one into a work order, then submits the analysis for approval. The manager approves it or returns it."),
     L("القائد ثم المدير", "Leader, then manager"), ACC["rel"] + "\n" + ACC["mgr"],
     L(["القائد: يضيف الإجراءات بمسؤول وتاريخ", "يحوّل إجراءً إلى أمر عمل", "يرسل التحليل للاعتماد", "المدير: يعتمد التحليل"],
       ["Leader: adds the actions with an owner and a date", "Turns an action into a work order", "Submits the analysis for approval", "Manager: approves the analysis"]),
     L("الحالة «خطة العمل»، وأمر العمل الجديد مرتبط بالتحليل", "Status \"Action plan\"; the new work order is linked to the RCA"))
step(K3, L("5. التحقق من الفعالية والإغلاق", "5. Effectiveness check and closure"),
     L("بعد إنهاء كل الإجراءات يدخل التحليل فترة المتابعة: هل تكرر العطل؟ إذا لم يتكرر يغلقه المدير. في التدريب نشرح هذه المرحلة ولا ننتظرها.",
       "When all actions are done the RCA enters the effectiveness check: did the failure come back? If not, the manager closes it. In the training we explain this stage without waiting for it."),
     L("مدير الصيانة", "Maintenance manager"), ACC["mgr"],
     L(["تنفيذ الإجراءات وإغلاق أوامر عملها", "متابعة عدم تكرار العطل خلال الفترة", "إغلاق التحليل"],
       ["Actions carried out and their work orders closed", "Watch that the failure does not come back during the period", "Close the RCA"]),
     L("التحليل مغلق، ويظهر في تاريخ المعدة", "The RCA is closed and shows in the equipment history"), colour=NAVY)

# ===================================================================================================================== part 4
K4 = L("الجزء الرابع · جولة في المصنع", "Part 4 · Plant tour")
sl = slide(K4, L("خمس محطات، وكل محطة كود QR", "Five stations, each with a QR code"),
           L("قسّم القاعة إلى مجموعات، وكل مجموعة تبدأ من محطة مختلفة ثم تدور. أو اعرض المحطات بالترتيب ويعمل الجميع معًا. "
             "تذكير: الأكواد تُقرأ من صفحة «مسح QR» داخل التطبيق.",
             "Split the room into groups; each group starts at a different station and then rotates. Or show the stations in order and everyone works together. "
             "Reminder: the codes are read from the \"Scan QR\" page inside the app."))
table(sl, L([["المحطة", "المعدة", "الكود", "ما نسجله"],
             ["1", "Mixer Drive Bearing (Drive End)", "L1-MIX-M1-DRV-BRG-DE", "اهتزاز، حرارة، تزييت"],
             ["2", "Aeration Blower 1", "WWT-BLW1", "اهتزاز، تزييت، صيانة وقائية"],
             ["3", "Air Compressor 1", "UTIL-AIR-C1", "حرارة الطرد، صيانة وقائية"],
             ["4", "Mixer Gearbox", "L1-MIX-M1-DRV-GBX", "قراءة العداد، صيانة وقائية"],
             ["5", "Crusher Main Motor 400 kW", "L2-CRS-MTR", "تيار المحرك، تزييت"]],
            [["Station", "Equipment", "Code", "What we record"],
             ["1", "Mixer Drive Bearing (Drive End)", "L1-MIX-M1-DRV-BRG-DE", "Vibration, temperature, lubrication"],
             ["2", "Aeration Blower 1", "WWT-BLW1", "Vibration, lubrication, PM"],
             ["3", "Air Compressor 1", "UTIL-AIR-C1", "Discharge temperature, PM"],
             ["4", "Mixer Gearbox", "L1-MIX-M1-DRV-GBX", "Meter reading, PM"],
             ["5", "Crusher Main Motor 400 kW", "L2-CRS-MTR", "Motor current, lubrication"]]),
      [1.2, 4.0, 3.4, 3.5], Inches(1.9), 15)

station(1, "L1-MIX-M1-DRV-BRG-DE", L("محمل مجموعة إدارة الخلاط (جهة الإدارة)", "Mixer drive bearing (drive end)"),
        L("نقطتا قياس على نفس المحمل: الاهتزاز والحرارة، ونقطة تزييت. اطلب إدخال قيمة عالية عمدًا من متدرب واحد لنرى الإنذار.",
          "Two measurement points on the same bearing – vibration and temperature – and a lubrication point. Ask one trainee to enter a high value on purpose so we see the alarm."),
        L(["امسح الكود: تفتح صفحة المحمل", "تبويب القياسات: افتح VIB-MIX-DE وسجّل قراءة الاهتزاز (mm/s)", "سجّل حرارة المحمل TMP-MIX-DE",
           "تبويب التزييت: راجع نقطة التزييت وموعدها", "لاحظ لون الحالة بعد القراءة: طبيعي، تحذير، إنذار"],
          ["Scan the code: the bearing's page opens", "Meters / PdM tab: open VIB-MIX-DE and record the vibration (mm/s)", "Record the bearing temperature TMP-MIX-DE",
           "Lubrication tab: look at the lubrication point and its due date", "Notice the status colour after the reading: normal, warning, alarm"]),
        L("الفني (tech1/tech2) · مهندس الاعتمادية يتابع المخطط البياني", "Technician (tech1/tech2) · reliability engineer follows the chart"))
station(2, "WWT-BLW1", L("نافخ التهوية 1", "Aeration blower 1"),
        L("معدة بها كل شيء: قياس اهتزاز، نقطة تزييت، وخطة صيانة وقائية. اعرض الخطة: البنود والمواعيد القادمة.",
          "Equipment with everything: a vibration point, a lubrication point and a PM plan. Show the plan: its items and next dates."),
        L(["امسح الكود", "سجّل اهتزاز المحمل VIB-AER1", "نفّذ مهمة التزييت إن كانت مستحقة وسجّلها", "افتح خطة الصيانة الوقائية: البنود والمواعيد القادمة"],
          ["Scan the code", "Record the bearing vibration VIB-AER1", "Do the lubrication task if it is due and record it", "Open the PM plan: its items and next dates"]),
        L("الفني · المخطط يراجع الخطة", "Technician · planner reviews the plan"))
station(3, "UTIL-AIR-C1", L("ضاغط الهواء 1", "Air compressor 1"),
        L("قراءة الحرارة عند خروج الهواء، وخطة صيانة وقائية. سؤال: ماذا يحدث إذا تجاوزت القراءة حد الإنذار؟ (تنبيه للمسؤولين).",
          "Discharge temperature reading and a PM plan. Question: what happens when a reading passes the alarm limit? (An alert to the people responsible.)"),
        L(["امسح الكود", "سجّل حرارة الطرد TMP-C1-OUT", "راجع خطة الصيانة الوقائية للضاغط", "من صفحة المعدة: راجع أوامر العمل السابقة"],
          ["Scan the code", "Record the discharge temperature TMP-C1-OUT", "Look at the compressor's PM plan", "On the equipment page: look at past work orders"]),
        L("الفني · المشرف يتابع التنبيهات", "Technician · supervisor follows the alerts"))
station(4, "L1-MIX-M1-DRV-GBX", L("صندوق تروس الخلاط", "Mixer gearbox"),
        L("عدّاد ساعات التشغيل: بعض خطط الصيانة الوقائية تعتمد على الساعات وليس على التاريخ. سجّل قراءة أكبر من السابقة.",
          "Running-hours meter: some PM plans run on hours, not on dates. Record a reading higher than the last one."),
        L(["امسح الكود", "تبويب العدادات: سجّل قراءة عداد ساعات التشغيل", "راجع خطة الصيانة الوقائية للصندوق", "سؤال: متى تصبح الخطة المعتمدة على الساعات مستحقة؟"],
          ["Scan the code", "Meters tab: record the running-hours reading", "Look at the gearbox's PM plan", "Question: when does an hours-based plan become due?"]),
        L("الفني · المخطط", "Technician · planner"))
station(5, "L2-CRS-MTR", L("المحرك الرئيسي للكسارة 400 كيلوواط", "Crusher main motor 400 kW"),
        L("محطة الكهرباء: تيار المحرك. فني الكهرباء يسجّل القراءة. ونقطة تزييت لمحامل المحرك.",
          "The electrical station: motor current, recorded by the electrical technician. Plus a lubrication point for the motor bearings."),
        L(["امسح الكود", "سجّل تيار المحرك CUR-CRS-MTR (أمبير)", "راجع نقطة تزييت المحرك", "إذا وجدت ملاحظة: بلّغ عن مشكلة من نفس الصفحة"],
          ["Scan the code", "Record the motor current CUR-CRS-MTR (A)", "Look at the motor's lubrication point", "If you notice something: raise a work request from the same page"]),
        L("فني الكهرباء (tech3) · مشرف الكهرباء", "Electrical technician (tech3) · electrical supervisor"))

# ===================================================================================================================== part 5
cards(L("الجزء الخامس · التخطيط والمخزن والمؤشرات", "Part 5 · Planning, stores and KPIs"), L("ثلاث مجموعات في نفس الوقت", "Three groups at the same time"),
      L("كل مجموعة تعمل على شاشتها لعشر دقائق ثم تعرض ما وجدته على الباقين في دقيقتين.",
        "Each group works on its screen for ten minutes, then shows the others what it found in two minutes."),
      L([("المخطط", "• الجدول الأسبوعي: اقترح الأسبوع القادم\n• راجع ما تم تأجيله ولماذا (بدون ساعات مقدرة، أطول من وردية، مهارة غير متوفرة)\n• راجع الخطط المستحقة", TEAL),
         ("أمين المخزن", "• ابحث عن قطعة غيار وراجع رصيدها\n• راجع الحجوزات والصرف الذي تم اليوم\n• راجع القطع المستخدمة على الطاحونة", AMBER),
         ("المدير ومدير المصنع", "• مؤشرات الأداء وألوانها مقابل الأهداف\n• أوامر العمل المفتوحة والمتأخرة\n• تحليلات السبب الجذري الجارية", NAVY)],
        [("Planner", "• Weekly schedule: propose next week\n• Look at what was deferred and why (no estimated hours, longer than a shift, missing skill)\n• Look at the plans that are due", TEAL),
         ("Storekeeper", "• Find a spare part and check its stock\n• Look at today's reservations and issues\n• Look at the parts used on the mill", AMBER),
         ("Manager and plant director", "• KPIs and their colours against the targets\n• Open and overdue work orders\n• Root cause analyses in progress", NAVY)]),
      cols=3, bsize=16)

# ===================================================================================================================== part 6
bullets_slide(L("الجزء السادس · الختام", "Part 6 · Wrap-up"), L("مراجعة سريعة", "Quick review"),
              L("أسئلة سريعة للقاعة؛ من يجيب يشرح على هاتفه. ثم أسئلة مفتوحة.",
                "Quick questions to the room; whoever answers shows it on their phone. Then open questions."),
              L(["من يقبل البلاغ ويحوّله إلى أمر عمل؟ ومن يعتمده؟",
                 "متى يُسجَّل العزل، ومتى يُزال؟",
                 "لماذا نسجّل المشكلة والسبب والعلاج عند الإنهاء؟",
                 "ما الفرق بين صيانة وقائية بالتاريخ وأخرى بساعات التشغيل؟",
                 "من يقرر بدء تحليل السبب الجذري؟ ومتى يُغلق؟",
                 "كيف أفتح صفحة معدة في ثوانٍ؟"],
                ["Who accepts a request and turns it into a work order? Who approves it?",
                 "When is the isolation recorded, and when is it removed?",
                 "Why do we record the problem, cause and remedy at the finish?",
                 "What is the difference between date-based and running-hours PM?",
                 "Who decides to start a root cause analysis? When is it closed?",
                 "How do I open an equipment page in seconds?"]))

sl = slide(L("شكرًا لكم", "Thank you"), L("الخطوة التالية: نظامكم أنتم", "Next step: your own system"),
           L("اختم بما يحدث بعد التدريب: إعداد نظام المصنع ببياناته، ونفس الأدوار والخطوات التي تدربوا عليها اليوم.",
             "Close with what happens after the training: your plant's own system with its data, and the same roles and steps practised today."), dark=True)
text(sl, M, Inches(1.95), W - 2 * M, Inches(3.5), L(
    ["ما فعلتموه اليوم هو نفس العمل اليومي في نظامكم: نفس الشاشات ونفس الأدوار.",
     "النظام التجريبي متاح دائمًا للتدرّب، ويعود إلى حالته الأصلية كل ليلة.",
     "الموقع: plantpulse-cmms.com · للتواصل: sales@plantpulse-cmms.com"],
    ["What you did today is the same daily work in your own system: the same screens and the same roles.",
     "The demo is always there to practise, and goes back to its original state every night.",
     "Website: plantpulse-cmms.com · Contact: sales@plantpulse-cmms.com"]), 22, color=WHITE, bullets=True)

prs.save(OUT)
print("ok", N[0], "slides")
