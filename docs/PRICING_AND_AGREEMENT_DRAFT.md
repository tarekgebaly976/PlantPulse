# PlantPulse CMMS – price list and subscription agreement (DRAFT, 28 Nov 2026)

> **مسودة للمراجعة – مش نهائية.** الأسعار تقريبية وطارق هو اللي بيقرر. الاتفاقية نموذج مبسط ومش استشارة قانونية؛
> لازم محامي يراجعها (القانون السعودي ونظام حماية البيانات الشخصية PDPL) قبل أول توقيع.
> الجزء اللي هيروح للعميل بالإنجليزي؛ ملاحظات طارق بالعربي في الآخر.

---

## Part A – Price list (USD, per plant, per month)

One **plant** = one site with its own PlantPulse system (own database, own address `<name>.plantpulse-cmms.com`,
nightly backups). Prices exclude VAT.

| | **Essential** | **Professional** | **Plant+** |
|---|---|---|---|
| Monthly, billed yearly | **$290** | **$590** | **$990** |
| Monthly, billed monthly | $340 | $690 | $1,150 |
| Named users | up to 15 | up to 50 | unlimited |
| Assets | up to 1,000 | up to 5,000 | unlimited |
| Work requests and work orders, approvals, QR labels | ✓ | ✓ | ✓ |
| Preventive maintenance and lubrication routes | ✓ | ✓ | ✓ |
| Spare parts and stores | ✓ | ✓ | ✓ |
| Android app (Google Play) and phone web app, offline field work | ✓ | ✓ | ✓ |
| KPIs (MTBF, MTTR, PM compliance, availability, OEE) | ✓ | ✓ | ✓ |
| English, Arabic and Bengali | ✓ | ✓ | ✓ |
| Weekly maintenance schedule (automatic proposal, two-step approval) | – | ✓ | ✓ |
| Skill matrix and certificates | – | ✓ | ✓ |
| Condition monitoring (readings, limits, Nelson rules), RCA | – | ✓ | ✓ |
| Shutdowns, contractors, budget | – | ✓ | ✓ |
| Production module (daily production reports, daily logs, production KPIs, safety incidents) | – | – | ✓ |
| Support | e-mail, next working day | e-mail + WhatsApp, same working day | e-mail + WhatsApp, same working day, monthly review call |

### One-time services
| Service | Price |
|---|---|
| Setup (system, departments, users, first training session online) | included |
| **Data entry help**: we turn your files (assets, PM plans, spare parts, lubrication) into PlantPulse imports | from **$1,500** (Essential) · **$2,500** (Professional) · **$4,000** (Plant+), depending on the files |
| On-site training and go-live support | $450 per day + travel |
| Extra plant of the same company | 20 % off each further plant |

### Trial and pilot
* **30-day free trial** on your own PlantPulse system (not the public demo). Nothing is charged automatically.
* **Founding customers** (first 5 plants): 3-month pilot at **50 %**, then the yearly price fixed for 2 years.

---

## Part B – Subscription agreement (short form)

**Between** PlantPulse ("we") and the customer named in the order form ("you").

1. **Service.** We provide PlantPulse CMMS as an online service for the plant(s) and package in the order form, with
   the features listed for that package on the day of signing. New features may be added; listed features will not be
   removed during the term.
2. **Term.** 12 months from the start date (or monthly, if billed monthly), renewed for the same period unless either
   side gives 30 days' written notice.
3. **Fees and payment.** As in the order form, in USD, invoiced in advance, payable within 30 days. Prices for the next
   term may change with 60 days' notice before renewal. Late payment: after a written reminder and 30 further days we
   may pause the service; your data is kept and nothing is deleted.
4. **Your data.** All data you or your users enter belong to you. We use them only to run the service and support you.
   We do not sell them or share them with third parties, except the hosting provider (Oracle Cloud, Riyadh region)
   and the e-mail sending service needed to run the service.
5. **Backups.** Nightly backups, checked, kept on the server for 14 days and copied to separate cloud storage.
6. **Availability.** We aim for the service to be available 24/7 and announce planned updates in advance, at a quiet
   time. During the first 12 months there is no financial service-level guarantee; outages over 24 hours in a month
   are credited at one day's fee per full day.
7. **Security.** Encrypted connections (HTTPS), passwords stored hashed, roles and permissions per user, account
   lock-out after failed sign-ins, audit log of important changes.
8. **Support.** As in your package. Support covers use of the system and faults; data entry beyond the one-time
   service is billed separately.
9. **Confidentiality.** Each side keeps the other's non-public information confidential, during the term and 3 years
   after it.
10. **End of contract.** On request within 30 days after the end, we give you a copy of your data (Excel/CSV of the
    main lists and a full database backup). After 60 days your system and its backups are deleted.
11. **Liability.** Our total liability under this agreement is limited to the fees paid in the last 12 months. Neither
    side is liable for indirect loss (lost production, lost profit). The system supports maintenance decisions; safety
    procedures (LOTO, permits) remain your responsibility.
12. **Personal data.** Users' names, e-mails, phone numbers and rosters are processed on your behalf and only for the
    service, in line with the applicable data protection law (Saudi PDPL where it applies).
13. **Law.** Laws of the Kingdom of Saudi Arabia; disputes first by good-faith discussion, then the competent courts in
    [city].

**Order form** (one page): customer, plant(s), package, billing (yearly / monthly), price, start date, one-time
services, contact persons, signatures.

---

## ملاحظات لطارق

- **منطق الأسعار:** البرامج العالمية (MaintainX، UpKeep، Fiix) بتاخد تقريبًا $20–$75 للمستخدم في الشهر. مصنع فيه 30
  مستخدم بيدفع عندهم $900–$2,000 في الشهر. باقة Professional بـ $590 أرخص بوضوح، وفيها الجدول الأسبوعي ومصفوفة
  المهارات ودعم بالعربي، ودول نقط بيعنا.
- **الدخل المتوقع:** 5 مصانع على Professional سنوي = حوالي $35,000 في السنة، غير خدمة إدخال البيانات.
- **التكلفة:** السيرفر الحالي بيشيل حوالي 10 عملاء، وبعد الترقية المجانية 30–40. يعني التكلفة شبه صفر لحد ما نحتاج
  سيرفر تاني.
- **مافيش حد تقني للمستخدمين أو الأصول دلوقتي**، الحدود دي في العقد بس. لو احتجنا نعمل عدّاد، فهو جزء من بند 20
  (لوحة الاستخدام).
- **ما كتبناش حاجة مش موجودة:** مافيش SSO، ولا دومين خاص للعميل، ولا SLA بنسبة مضمونة (عندنا سيرفر واحد). لما الحاجات
  دي تتعمل تتضاف لـ Plant+.
- **قرارات محتاجاك:** الأرقام النهائية، وهل نعمل خصم «Founding customers»، والمدينة في البند 13، وهل الكيان اللي هيوقّع
  شركة مسجلة ولا لسه (مهم للفواتير والضريبة).
