# PlantPulse – hands-on training: administration & shifts, and data import

Arabic version: `PlantPulse_Admin_Import_Training_Plan_AR.md`.

Two decks, each in English and Arabic, built by one script (same slides in both languages):

| Deck | English | Arabic | Slides |
|---|---|---|---|
| Administration, shifts and the weekly schedule | `PlantPulse_Admin_Shifts_Training.pptx` | `PlantPulse_Admin_Shifts_Training_AR.pptx` | 23 |
| Data upload and import | `PlantPulse_Data_Import_Training.pptx` | `PlantPulse_Data_Import_Training_AR.pptx` | 21 |

`python docs/guides/source/build_admin_import_training_decks.py <out.pptx> en|ar admin|import`

Trainee files: `PlantPulse_Import_Training_Kit.zip` – one folder per group (Group-1 … Group-8), each with its own codes
(TRN1-…, TRN2-…) so groups never clash in the shared demo. Rebuild it a day or two before a training so the work-plan
and shutdown dates fall in the coming weeks:
`python docs/guides/source/build_import_training_kit.py <folder> 8`

## Format
- Laptops, two trainees each, in the public demo (https://demo.plantpulse-cmms.com). About 2.5 hours per deck.
- Audience: administrators, maintenance managers, planners, engineers (admin deck); administrators, planners,
  reliability engineers (import deck).
- No passwords on the slides: the trainer reads the demo password from the "Try the demo" e-mail.

## Deck 1 – Administration, shifts and the weekly schedule
1. Users and permissions: new user, departments (who sees what), edit / reset / disable / remove, import users from
   Excel (kit file 11), roles and permissions (look only), workflow (look only).
2. Plant set-up: departments and failure codes (failure-code Excel), plant settings, Auto / Manual and Waiting for
   release, daily summary, audit log, jobs, integration tokens.
3. Shifts and skills: shift types and teams (generate from pattern), roster from Excel, manpower, shift handover,
   skill matrix, skills a job needs.
4. Weekly maintenance schedule: roster and stop windows, propose, deferral reasons, hand changes, engineer approval,
   final approval, dates in My work.

Accounts: admin@ (administration), manager@ (shifts, final approval), engineer@ (skills, first approval),
planner@ (job skills, proposal) – all @demo.example.com.

## Deck 2 – Data upload and import
1. Golden rules: template → fill → Preview → fix → Import at 0 errors; all or nothing; duplicates refused; order.
   Exercise: kit file 00 (Preview only) has five rows with five different mistakes.
2. Base: equipment (01), spare parts with opening stock (02).
3. Plans: PM (03), lubrication (04), condition monitoring (05), past readings (06 – the vibration rises at the end).
4. History and work: work-order history (07) and spare-parts history (08), work plan (09), shutdown (10), users (11),
   roster (template from the app).
5. After import: checks, QR labels for the new equipment, export and replace plans, data onboarding (look only in the demo).

Account: admin@demo.example.com (has every import permission).

## Tested
Every kit file was previewed and imported into a local copy of the demo: groups 1 and 2 imported all eleven files with
0 errors; importing group 1 a second time was refused ("already exists"); file 00 shows exactly its five errors.

## Points to watch
- The demo's administrator account is shared with all visitors until the nightly reset (03:00 Riyadh): change only what
  the slides ask; Roles and permissions, Workflow and Plant settings are look-only; never change the shared accounts' passwords.
- Each group imports only its own folder, in the order of the numbers.
- In the real plant each import needs its permission (e.g. users and history: administrator; PM and lubrication: planner;
  condition monitoring: reliability engineer).
