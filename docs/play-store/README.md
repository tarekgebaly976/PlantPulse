# PlantPulse – Google Play listing kit

> **Status 2026-12-01: version 3 live.** “PlantPulse CMMS – Maintenance” (`io.plantpulse.app`):
> https://play.google.com/store/apps/details?id=io.plantpulse.app. It starts at https://plantpulse-cmms.com/app, where
> the user types the company code once (section 0). Checked on a phone: `opi` and `demo` open full screen (the additional
> trusted origins are in the build); `obeikan` answers the real system (checked in a browser after commit 9cba4b0,
> which stopped customers' containers from answering for app.plantpulse-cmms.com). Server: `site.sh app-live on`, `customer.sh launch-update-all`
> and `demo.sh launch-update` done. Play Console (sent for review 2026-12-01): privacy URL and delete-account URL on
> the website, English full description with the company code, and the Arabic store listing (name, short and full
> description; it had never been entered before). The sections below are kept as the record of what was submitted.

## 0. Version 3: one app for every company (prepared 2026-11-30)

The app starts at **https://plantpulse-cmms.com/app** (website, `site/public/app.html`) instead of the real system. The
first time, the user types the company code; the page asks `GET /api/company?code=…` and remembers the answer on the
phone, then opens `https://<code>.plantpulse-cmms.com` (a customer of `scripts/customer.sh`), `demo` (the public demo)
or an extra code from `scripts/site.sh app-code` (e.g. the real system at app.plantpulse-cmms.com). Next time it opens
the company straight away, also offline (each system caches its own pages). Inside the app the sign-in page shows
"Another company? Change the company code" (`/app?change=1`). No list of companies is shown anywhere.

Server side, before the new version is uploaded (Cloud Shell):
1. `sudo git -C /opt/cmms pull`, then `sudo bash /opt/cmms/scripts/site.sh update` (website + Caddy: `/app`, `/privacy`,
   `/delete-account`, and `/.well-known/assetlinks.json` on the website, the demo and every customer).
2. A code for the real system: `sudo bash /opt/cmms/scripts/site.sh app-code <code> app.plantpulse-cmms.com`;
   check all codes: `sudo bash /opt/cmms/scripts/site.sh app-codes`.
3. The demo and customers get "Change the company code" with their next update (`demo.sh launch-update`,
   `customer.sh launch-update-all`); the real system with its next release.

Building version 3 (on the PC that holds the signing key of versions 1–2; never in a chat):
| Setting | Value |
|---|---|
| Package ID | `io.plantpulse.app` (unchanged) |
| Host / start URL | `plantpulse-cmms.com` / `/app` (manifest: https://plantpulse-cmms.com/app.webmanifest) |
| Version code / name | `3` / `1.1.0` (higher than the live version) |
| Signing key | the existing upload key (same keystore, alias and passwords as version 2) |
| Additional trusted origins (full screen there too) | `app.plantpulse-cmms.com`, `demo.plantpulse-cmms.com`, and each customer, e.g. `opi.plantpulse-cmms.com`, `qena.plantpulse-cmms.com` |

A customer added after the build works in the app as well, with a thin address bar on top until the next app version
lists it. The same `deploy/well-known/assetlinks.json` (upload key + Google Play app signing key) is served on every one
of these addresses, so it does not change.

Play Console for version 3: **Privacy policy URL** → `https://plantpulse-cmms.com/privacy`; **Data safety → delete
account URL** → `https://plantpulse-cmms.com/delete-account`; full description: replace "sign in with the account your
maintenance administrator gives you" by the text in section 1. Release notes: "One app for every company: enter your
company code once."
After it is live: `sudo bash /opt/cmms/scripts/site.sh app-live on` (welcome e-mails then give the app and the code),
then `sudo bash /opt/cmms/scripts/customer.sh launch-update-all` (customers' sign-in pages then offer the app).

---

Everything Play Console asks for, ready to paste. Images are in this folder; all screenshots use the
DEMO sample organisation (no company data).

| Item | File | Size |
|---|---|---|
| App icon | `icon-512.png` | 512×512 |
| Feature graphic | `feature-graphic-1024x500.png` | 1024×500 |
| Phone screenshots (upload all 8, in order) | `1-dashboard.png` … `8-dashboard-ar.png` (home, QR, jobs offline, weekly schedule, skill matrix, vibration trend, Nelson rules, Arabic); remake with `node scripts/site-screenshots.js docs/play-store --play` | 1080×1920 |

---

## 1. Main store listing

**App name** (≤30): `PlantPulse – Maintenance`
**Category**: Business (alternative: Productivity) · **Tags**: Business, Productivity
**Contact e-mail**: a support address you are happy to show publicly (not a personal one if you can avoid it)
**Website** (optional): `https://plantpulse-cmms.com` (first submitted as `https://84-8-106-22.sslip.io`, which still works)
**Privacy policy URL**: `https://plantpulse-cmms.com/privacy` (since version 3; before: `https://app.plantpulse-cmms.com/privacy`)

### English (en-US) – default (updated 2026-11-25)

**Short description** (≤80):
```
Work orders, PM, offline jobs and weekly schedules for plant maintenance teams
```

**Full description** (≤4000):
```
PlantPulse is a maintenance management system (CMMS) for industrial plants. Work orders, preventive maintenance, lubrication, condition monitoring, spare parts and the weekly maintenance schedule in one app, on the shop floor and in the office.

PlantPulse is for companies that run it: enter your company code once, then sign in with the account your maintenance administrator gives you. Just looking? Use the code demo.

WORK ORDERS
• Raise a work request in seconds, with standard symptoms and a photo
• Plan, assign, start and complete jobs; record labour, parts and the failure cause
• Home and "My work" show each technician what is due today

WORKS WITHOUT INTERNET
• Scan any equipment QR code and raise requests with photos with no signal
• Carry out work orders offline: checklist, readings, hours and parts
• Everything is sent when the phone is back online, with a check if a colleague changed the same job

WEEKLY MAINTENANCE SCHEDULE
• One tap proposes the week: approved jobs placed on the technicians on shift
• Matches trade, skills, valid certificates and LOTO / permit sign-off
• Jobs that need the line stopped go into the line's stop windows
• A clear reason for every deferred job; the engineer, then the manager approves

SKILL MATRIX
• Skill levels and certificate expiry dates for every technician
• Required skills on work orders and job plans
• A warning where only one person, or nobody, is qualified

PREVENTIVE MAINTENANCE & LUBRICATION
• Time- and meter-based PM plans that create work orders automatically
• Lubrication routes with points, lubricants and intervals
• Overdue and upcoming work at a glance

CONDITION MONITORING & RELIABILITY
• Vibration, temperature, oil and other readings against warning and alarm limits
• Control charts with the eight Nelson rules and their probable cause, so drift is seen before an alarm
• Root cause analysis (5W1H, 5 Whys, fishbone) with an action plan
• Failure-mode Pareto, MTBF, MTTR and KPI targets on your own dashboard

ASSETS
• Asset tree with search, QR code labels and a built-in scanner
• The full history of every machine in one place

BUILT FOR REAL PLANTS
• English, Arabic (right to left) and Bengali
• Roles for managers, planners, supervisors, engineers and technicians, each seeing their own departments
• Shift rosters, handovers and notifications by department
• Excel import and export for assets, plans, users and readings

Your organisation's data stays on its own server and is sent only over encrypted connections.
```

### Arabic (ar) (entered in Play Console 2026-12-01)

**App name**: `PlantPulse – الصيانة`

**Short description**:
```
أوامر العمل والصيانة الوقائية والعمل بدون إنترنت والجدول الأسبوعي لفرق الصيانة
```

**Full description**:
```
PlantPulse نظام لإدارة الصيانة (CMMS) للمنشآت الصناعية. أوامر العمل والصيانة الوقائية والتزييت ومراقبة الحالة وقطع الغيار والجدول الأسبوعي للصيانة في تطبيق واحد، في أرض المصنع وفي المكتب.

التطبيق مخصص للشركات التي تستخدمه: أدخل كود الشركة مرة واحدة، ثم سجّل الدخول بالحساب الذي يعطيك إياه مسؤول الصيانة. تريد التجربة فقط؟ استخدم الكود demo.

أوامر العمل
• طلب عمل خلال ثوانٍ مع أعراض قياسية وصورة
• تخطيط وتكليف وبدء وإنهاء الأعمال مع تسجيل العمالة وقطع الغيار وسبب العطل
• الصفحة الرئيسية و"أعمالي" تعرض لكل فني المطلوب منه اليوم

يعمل بدون إنترنت
• امسح رمز QR لأي معدة وارفع طلبات بالصور بدون تغطية
• نفّذ أوامر العمل بدون إنترنت: قائمة الفحص والقراءات والساعات وقطع الغيار
• كل شيء يُرسَل عند عودة الاتصال، مع فحص إن كان زميل غيّر نفس العمل

الجدول الأسبوعي للصيانة
• بلمسة واحدة يُقترح الأسبوع: الأعمال المعتمدة توزَّع على الفنيين في الوردية
• حسب التخصص والمهارات والشهادات السارية واعتماد LOTO / تصريح العمل
• الأعمال التي تحتاج توقف الخط توضع في نوافذ توقف خطها
• سبب واضح لكل عمل مؤجَّل؛ يعتمده المهندس ثم المدير

مصفوفة المهارات
• مستوى كل فني في كل مهارة وتاريخ انتهاء شهاداته
• المهارات المطلوبة في أوامر العمل وخطط العمل
• تنبيه حين يكون شخص واحد فقط مؤهلًا أو لا أحد

الصيانة الوقائية والتزييت
• خطط صيانة حسب الوقت أو العدّاد تُنشئ أوامر العمل تلقائيًا
• مسارات تزييت بالنقاط والزيوت والفترات
• الأعمال المتأخرة والقادمة في لمحة

مراقبة الحالة والاعتمادية
• قراءات الاهتزاز والحرارة والزيت وغيرها مقابل حدود التحذير والإنذار
• خرائط تحكم بقواعد نيلسون الثمانية وسببها المحتمل، فيُكتشف الانحراف قبل الإنذار
• تحليل السبب الجذري (5W1H ولماذا الخمسة وعظم السمكة) مع خطة إجراءات
• باريتو أنماط الأعطال وMTBF وMTTR ومستهدفات المؤشرات على لوحتك الخاصة

المعدات
• شجرة معدات مع بحث وملصقات QR وماسح مدمج
• السجل الكامل لكل ماكينة في مكان واحد

مصمم للمصانع الحقيقية
• العربية (من اليمين لليسار) والإنجليزية والبنغالية
• أدوار للمدير والمخطط والمشرف والمهندس والفني، كلٌّ يرى أقسامه
• جداول الورديات والتسليم والإشعارات حسب القسم
• استيراد وتصدير Excel للمعدات والخطط والمستخدمين والقراءات

بيانات منشأتك تبقى على خادمها الخاص ولا تُنقل إلا عبر اتصال مشفّر.
```

---

## 2. App content (Policy → App content)

### Privacy policy
`https://plantpulse-cmms.com/privacy` (since 2026-12-01; before `https://app.plantpulse-cmms.com/privacy`, first `https://84-8-106-22.sslip.io/privacy`)

### Ads
**No, my app does not contain ads.**

### App access
**All or some functionality is restricted** → add instructions:
- Name: `Demo account`
- Username: `manager@demo.example.com`
- Password: *(the demo password you chose on the server – type it only into Play Console)*
- Other information:
  `Sign in with the account above. It belongs to a separate DEMO organisation with sample data only. No other steps are needed.`

Create the demo organisation once on the server (it is separate from the real one; you type the password, it is never shown):
```
cd /opt/cmms && sudo docker compose -f deploy/docker-compose.yml --env-file deploy/.env exec api python -m app.cli seed-demo
```

### Content rating (IARC questionnaire)
- Category: **All other app types** (Utility / Productivity / Communication / Other)
- Violence, sexual content, profanity, drugs, gambling, horror: **No** to all
- Do users interact or exchange content? **Yes** – users inside the same organisation see each other's work orders and comments. (No public chat, no strangers.)
- Shares user location? **No** · Allows purchases of digital goods? **No** · Unrestricted internet browser? **No**
- Expected result: **Everyone / PEGI 3**

### Target audience and content
- Target age: **18 and over** only
- Appeals to children? **No**

### News app: **No** · COVID-19 tracing: **No** · Government app: **No** · Financial features: **None**
### Health apps: **None**

### Data safety
Overview:
- Collects or shares required user data? **Yes**
- All data encrypted in transit? **Yes** (HTTPS only)
- Way for users to request deletion? **Yes** – "Users ask their organisation's administrator, who can deactivate the account and delete personal data. Contact: <support e-mail>."
- Data shared with third parties? **No** · Sold? **No**

Data types collected (for every one: Collected = Yes, Shared = No, Processed ephemerally = No, **Required**, purposes = **App functionality** + **Account management**; for "Other actions / diagnostics" also **Fraud prevention, security and compliance**):

| Section | Type | Why |
|---|---|---|
| Personal info | Name | user's name on work orders |
| Personal info | Email address | sign-in |
| Personal info | User IDs | account and employee number |
| Photos and videos | Photos | photos attached to requests and work orders (optional for the user) |
| App activity | Other user-generated content | work orders, comments, readings |
| App activity | Other actions | audit log of changes |
| Device or other IDs | – | **not collected** |
| Location | – | **not collected** |

(IP address and sign-in times are kept in the security log: declare under **App activity → Other actions**, purpose **Security**.)

---

## 3. Closed testing (required for new personal accounts)

1. **Testing → Closed testing → Create track** (or use "Alpha").
2. **Testers**: create a Google Group (e.g. plantpulse-testers@googlegroups.com) or an e-mail list, and add
   at least **12 people** with Google accounts who have an Android phone.
3. **Create release** → upload the `.aab` from PWABuilder → release name `1.0.0 (1)` → notes "First test release".
4. Fill **Countries**: Saudi Arabia (and any others) → **Review and roll out**.
5. Send testers the **opt-in link** shown on the track. Each one opens it, taps *Become a tester*, then installs from Play.
6. Testers must **keep the app installed for 14 days in a row** and open it now and then. Collect feedback.
7. After 14 days with ≥12 testers: **Dashboard → Apply for production** and answer the short questionnaire
   (who tested, what feedback, what changed).
8. After approval: **Production → Create release** (same or newer `.aab`) → roll out.

Before step 3 the server must serve `/.well-known/assetlinks.json` (from PWABuilder's package),
otherwise the app shows a browser address bar.
