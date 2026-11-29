---
name: plantpulse-templates
description: Turn a plant's raw maintenance or production data (messy Excel, CSV, PDF, photos of tables, exports from another CMMS) into PlantPulse CMMS import templates – equipment/assets, spare parts, failure modes, PM, lubrication, PdM, shutdown packages, work-order and spare-parts history, open work orders, and customer orders for the paper-machine cutting plan. Use when someone asks to prepare, convert, clean or map data "for PlantPulse", "into the import template", or for a Data onboarding request.
---

# PlantPulse import templates from raw plant data

You prepare files that a person then imports into PlantPulse. **You never import anything yourself**: the
customer's administrator previews every file in the app and confirms it. Your job is files that pass that preview
the first time, and a clear list of everything you were not sure about.

## Files in this skill
- `reference/<kind>.md`: one per template: file name, required columns, every column with its allowed values,
  the checks the app makes, and what must be imported first. **Read the file of each kind you produce.**
- `reference/templates.json`: the same, machine-readable (used by the script).
- `scripts/make_templates.py`: writes the `.xlsx` files from your rows and runs the checks that need no plant data.

These are generated from the PlantPulse code (`scripts/build_template_skill.py`); do not edit them.

## Kinds, in import order
1 `assets` · 2 `parts` · 3 `failure_codes` · 4 `pm_plans` · 5 `lube_plans` · 6 `pdm_plans` · 7 `shutdown_plan` ·
8 `wo_history` · 9 `parts_history` · 10 `work_orders` · 11 `cutting_orders`

A later kind refers to codes of an earlier one (a PM plan's `asset_code` must be an asset). Keep codes identical
across all files you produce.

**Not done with this skill:** users and shift rosters. They hold personal data and the app gives the administrator
its own template, already filled with the plant's people. Say so if asked.

## Privacy first
Before you work on the content:
- Replace personal names (technicians, operators, managers) with blanks or roles, unless the column needs them and
  the person who gave you the file confirms it may stay (`technician` in history is optional: leave it blank).
- Replace customer names in production or order data with codes (`Customer A`, `Customer B`, …). Keep the mapping
  in the notes for the plant only if asked; never invent real names.
- Do not keep prices or salaries the template does not ask for.

## Steps
1. **Find out what you have.** List the files and sheets, what each one seems to hold, and which kinds it maps to.
   One raw file can feed several kinds (an equipment list with PM tasks → `assets` + `pm_plans`).
2. **Ask for the plant's reference data when a file refers to it**, instead of guessing:
   - department codes of the plant (for `assets.department_code`);
   - the plant's current asset codes if the assets are already in PlantPulse (export from the Assets page) –
     needed for every `asset_code` column;
   - spare-part codes already in PlantPulse (for `parts_history.part_code`);
   - for `cutting_orders`: the paper machine's grade codes and its sheeter / rewinder codes (Production settings).
   If you cannot get them, go on and list the assumption in the notes.
3. **Map columns** to the template columns in `reference/<kind>.md`. Use only those column names, spelled exactly.
4. **Normalise values** to what the reference allows:
   - dates `YYYY-MM-DD`, date-times `YYYY-MM-DD HH:MM`; read day/month order from the file as a whole (a value
     like 25/03 tells you it is day-first) and say which order you used;
   - frequencies: `weekly`, `monthly`, `quarterly`, `semiannual`, `yearly` … or a number of days ("every 3 months"
     → `quarterly`, "1000 h" → write the days only if the running hours per day are known, otherwise ask);
   - yes/no columns: `yes` / `no`; criticality `A`/`B`/`C`; priority `P1`–`P4`;
   - asset hierarchy: `production_line` → `unit` → `assembly` → `sub_assembly` → `component`, each row's parent one
     level (or more) above it and in the same department.
5. **Never invent data.** A required value that is not in the source is left blank and listed in the notes; an
   optional one is just left blank. If the plant has no equipment codes, propose a code pattern (e.g.
   `PM1-DRY-CYL01`), apply it, and say so at the top of the notes so the plant can approve it.
6. **Write the files** with the script: put the rows in a JSON file keyed by kind, then run
   `python3 scripts/make_templates.py rows.json out/`. Fix every problem it prints and run it again until all
   files are OK.
7. **Hand over**:
   - the `.xlsx` files (names as the script writes them: `<kind>_import_template.xlsx`), and
   - a short notes file (`notes.md`, in the language of the conversation) with: source → template mapping,
     assumptions, rows left out and why, values you changed (before → after), blanks that need the plant's input,
     and the import order of the files.

## Remind the person who imports
Import the files in the order above. On each page: Preview → fix what `errors.csv` lists → Import. Nothing is
saved while any row has an error, so a file can be corrected and uploaded again.
