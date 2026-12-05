"""Excel files for the hands-on import training in the public demo: one folder per group, each with its own codes
(TRN1-…, TRN2-…), so several groups can import into the same shared demo without clashing. Every file has the app's
import columns (header row + sample rows) and is imported in the order of its number.

Scenario: the plant has installed a new cooling water system. Each group brings it into PlantPulse: equipment, spare
parts, PM, lubrication, condition monitoring with past readings, history from the old system, a work plan for next
week, a shutdown and new team members. The demo goes back to its sample data every night, so the kit can be used again.

argv: out_dir [groups=8]"""

import os
import sys
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

OUT = sys.argv[1]
GROUPS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
TODAY = date.today()


def nxt_sunday(d: date) -> date:
    return d + timedelta(days=(6 - d.weekday()) % 7 or 7)


def save(path: str, sheet: str, header: list[str], rows: list[list]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="23616D")
    for r in rows:
        ws.append(r)
    for i, h in enumerate(header):
        width = max([len(str(h))] + [len(str(r[i])) for r in rows if i < len(r) and r[i] is not None])
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = min(max(width + 2, 10), 60)
    ws.freeze_panes = "A2"
    wb.save(path)


def kit(g: int) -> None:
    p = f"TRN{g}"
    d = os.path.join(OUT, f"Group-{g}")
    os.makedirs(d, exist_ok=True)
    line, pump, motor, tower, fan, fmotor = (f"{p}-CWS", f"{p}-CWS-P1", f"{p}-CWS-P1-MTR", f"{p}-CWS-CT1", f"{p}-CWS-CT1-FAN",
                                             f"{p}-CWS-CT1-FAN-MTR")
    save(os.path.join(d, "00_practice_find_the_errors.xlsx"), "assets",  # Preview only: five rows, five different mistakes
         ["code", "name", "department_code", "parent_code", "level", "criticality", "oem", "model", "serial_number", "install_date",
          "location", "description", "name_ar", "equipment_type"],
         [[f"{p}-X1", "Spare pump", "UTIL", f"{p}-NOPE", "unit", "B", None, None, None, None, None, None, None, None],
          [f"{p}-X2", "Booster pump", "UTIL", None, "unit", "B", None, None, None, None, None, None, None, None],
          [f"{p}-X3", "Dosing pump", "UTIL", None, "production_line", "X", None, None, None, None, None, None, None, None],
          [f"{p}-X4", "Make-up valve", "NOPE", None, "production_line", "C", None, None, None, None, None, None, None, None],
          [f"{p}-X5", "Drain valve", "UTIL", None, "production_line", "C", None, None, None, "31/12/2026", None, None, None, None]])
    save(os.path.join(d, "01_assets.xlsx"), "assets",
         ["code", "name", "department_code", "parent_code", "level", "criticality", "oem", "model", "serial_number", "install_date",
          "location", "description", "name_ar", "equipment_type"],
         [[line, f"Cooling Water System (training group {g})", "UTIL", None, "production_line", "B", None, None, None, None,
           "Utilities yard", "New cooling water system", "منظومة مياه التبريد", None],
          [pump, "Cooling Water Pump 1", "UTIL", line, "unit", "A", "KSB", "Etanorm 125-250", f"SN-{g}001", "2026-11-01",
           "Pump house", "Main circulation pump", "مضخة مياه التبريد 1", "Pumps"],
          [motor, "Cooling Water Pump 1 Motor 55 kW", "UTIL", pump, "assembly", "A", "ABB", "M3BP 250", f"SN-{g}002", "2026-11-01",
           "Pump house", None, "محرك مضخة مياه التبريد 1", "Electric Motors"],
          [tower, "Cooling Tower 1", "UTIL", line, "unit", "B", None, None, None, "2026-11-01", "Utilities yard", None, "برج التبريد 1", None],
          [fan, "Cooling Tower 1 Fan", "UTIL", tower, "assembly", "B", None, None, None, "2026-11-01", "Tower deck", None, "مروحة برج التبريد 1", "Fans"],
          [fmotor, "Cooling Tower 1 Fan Motor 30 kW", "UTIL", fan, "component", "B", "WEG", "W22", f"SN-{g}003", "2026-11-01",
           "Tower deck", None, "محرك مروحة برج التبريد 1", "Electric Motors"]])
    save(os.path.join(d, "02_spare_parts.xlsx"), "parts",
         ["code", "description", "oem_part_number", "manufacturer", "uom", "criticality", "is_critical_spare", "min_qty", "max_qty",
          "reorder_point", "safety_stock", "lead_time_days", "unit_price", "category", "warehouse", "qty_on_hand", "bin"],
         [[f"{p}-BRG-6312", "Ball bearing 6312 C3", "6312-C3", "SKF", "EA", "A", "yes", 2, 6, 2, 1, 21, 95, "Bearings", None, 4, "A-01"],
          [f"{p}-SEAL-45", "Mechanical seal 45 mm", "MG1-45", "EagleBurgmann", "EA", "A", "yes", 1, 3, 1, 1, 45, 640, "Seals", None, 2, "A-02"],
          [f"{p}-BELT-SPB", "V-belt SPB 2360", "SPB2360", "Gates", "EA", "B", "no", 3, 9, 3, 2, 14, 38, "Belts", None, 6, "B-04"],
          [f"{p}-FLT-CW", "Strainer element, cooling water", None, None, "EA", "C", "no", 2, 8, 2, 1, 10, 55, "Filters", None, 5, "C-11"]])
    save(os.path.join(d, "03_pm_plans.xlsx"), "pm_plans",
         ["asset_code", "frequency", "task", "trade", "duration_min", "crew", "shutdown_required", "start_date", "priority", "permit", "loto"],
         [[pump, "weekly", "1. Check for leaks at the mechanical seal 2. Check pressure gauges 3. Listen for abnormal noise",
           "Mechanical", 20, 1, "no", None, "P3", "no", "no"],
          [pump, "quarterly", "1. Check coupling alignment 2. Check foundation bolts 3. Clean strainer", "Mechanical", 120, 2, "yes",
           None, "P2", "yes", "yes"],
          [motor, "quarterly", "1. Check terminal box 2. Measure insulation resistance 3. Check earthing", "Electrical", 60, 1, "yes",
           None, "P2", "electrical", "yes"],
          [fan, "monthly", "1. Check belt tension and wear 2. Check blade condition 3. Check for vibration", "Mechanical", 45, 2,
           "yes", None, "P3", "work_at_height", "yes"]])
    save(os.path.join(d, "04_lubrication.xlsx"), "lube_plans",
         ["asset_code", "component", "lubricant_code", "lubricant_name", "lubricant_type", "viscosity_grade", "quantity", "unit",
          "method", "frequency", "route_code", "start_date", "point_code"],
         [[motor, "Drive-end bearing", f"{p}-EP2", "Lithium complex grease EP 2", "grease", "NLGI 2", 25, "g", "Grease gun", "monthly",
           f"{p}-LR-CWS", None, None],
          [motor, "Non-drive-end bearing", f"{p}-EP2", None, None, None, 20, "g", "Grease gun", "monthly", f"{p}-LR-CWS", None, f"{motor}-NDE"],
          [fmotor, "Drive-end bearing", f"{p}-EP2", None, None, None, 15, "g", "Grease gun", "monthly", f"{p}-LR-CWS", None, None],
          [fan, "Fan shaft bearings", f"{p}-EP2", None, None, None, 30, "g", "Grease gun", "monthly", f"{p}-LR-CWS", None, None]])
    save(os.path.join(d, "05_condition_monitoring.xlsx"), "pdm_plans",
         ["asset_code", "point_name", "technique", "unit", "frequency", "warning_high", "alarm_high", "warning_low", "alarm_low",
          "baseline", "trade", "start_date", "point_code", "priority"],
         [[motor, "Pump motor DE bearing vibration", "vibration", "mm/s", "weekly", 4.5, 7.1, None, None, 1.8, "Reliability", None,
           f"{p}-VIB-P1-DE", "critical"],
          [motor, "Pump motor DE bearing temperature", "temperature", "°C", "weekly", 80, 95, None, None, 55, "Reliability", None,
           f"{p}-TMP-P1-DE", "high"],
          [fmotor, "Fan motor current", "motor_current", "A", "weekly", 52, 58, None, None, 44, "Electrical", None, f"{p}-CUR-FAN", "normal"]])
    first = TODAY - timedelta(days=56)
    readings = []
    for i in range(8):  # eight weekly readings, the vibration rising at the end
        day = (first + timedelta(days=7 * i)).isoformat()
        readings += [[f"{p}-VIB-P1-DE", day, "09:00", [1.9, 2.0, 2.1, 2.0, 2.4, 2.9, 3.6, 4.8][i], "Weekly round" if i < 7 else "Rising – check bearing"],
                     [f"{p}-TMP-P1-DE", day, "09:05", [54, 55, 56, 55, 58, 61, 66, 72][i], None],
                     [f"{p}-CUR-FAN", day, "09:10", [43, 44, 44, 45, 44, 45, 46, 46][i], None]]
    save(os.path.join(d, "06_readings_history.xlsx"), "readings", ["point_code", "date", "time", "value", "note"], readings)
    save(os.path.join(d, "07_work_order_history.xlsx"), "wo_history",
         ["external_ref", "asset_code", "type", "title", "description", "trade", "failure_mode", "technician", "priority", "original_status",
          "breakdown", "reported_at", "started_at", "completed_at", "closed_at", "downtime_hours", "repair_minutes", "findings"],
         [[f"{p}-OLD-0001", pump, "breakdown", "Mechanical seal leaking", None, "Mechanical", "Seal failure", "Old system crew", "P1", "Closed",
           "yes", "2026-09-14 07:20", "2026-09-14 08:00", "2026-09-14 13:30", None, None, 330, "Seal faces worn; seal replaced"],
          [f"{p}-OLD-0002", fmotor, "breakdown", "Fan motor tripped on overload", None, "Electrical", None, "Old system crew", "P2", "Closed",
           "yes", "2026-10-03 22:10", "2026-10-03 22:40", "2026-10-04 01:10", None, None, 150, "Belt too tight; tension corrected"],
          [f"{p}-OLD-0003", pump, "preventive", "Quarterly pump inspection", None, "Mechanical", None, "Old system crew", "P3", "Closed",
           "no", "2026-10-20 08:00", "2026-10-20 08:30", "2026-10-20 10:30", None, None, 240, "Alignment within limits"]])
    save(os.path.join(d, "08_spare_parts_history.xlsx"), "parts_history",
         ["wo_external_ref", "part_code", "description", "quantity", "uom", "unit_cost", "used_on"],
         [[f"{p}-OLD-0001", f"{p}-SEAL-45", None, 1, "EA", 640, "2026-09-14"],
          [f"{p}-OLD-0002", f"{p}-BELT-SPB", None, 2, "EA", 38, "2026-10-04"],
          [f"{p}-OLD-0002", None, "Cable lugs 16 mm² (not in the parts list)", 6, "EA", 2.5, "2026-10-04"]])
    week = nxt_sunday(TODAY)
    save(os.path.join(d, "09_work_orders.xlsx"), "work_orders",
         ["asset_code", "title", "type", "priority", "due_date", "planned_start", "estimated_hours", "assign_to", "pm_plan_code", "description"],
         [[pump, "Replace strainer element", "corrective", "P3", (week + timedelta(days=2)).isoformat(), (week + timedelta(days=1)).isoformat(),
           2, "tech1@demo.example.com", None, "Pressure drop across the strainer is high"],
          [fan, "Inspect fan blades after storm", "inspection", "P2", (week + timedelta(days=1)).isoformat(), week.isoformat(),
           3, "tech2@demo.example.com", None, None]])
    save(os.path.join(d, "10_shutdown_plan.xlsx"), "shutdown_plan",
         ["shutdown_code", "shutdown_name", "shutdown_start", "shutdown_end", "package_code", "package_name", "asset_code", "duration_hours",
          "planned_manpower", "contractor_manpower", "owner", "predecessors", "material_status", "permit_status", "loto_status", "create_wo"],
         [[f"{p}-SD", f"Cooling water system stop (group {g})", f"{(week + timedelta(days=10)).isoformat()} 06:00",
           f"{(week + timedelta(days=11)).isoformat()} 18:00", "ISO", "Isolate and drain the system", line, 4, 2, 0,
           "mech.sup@demo.example.com", None, "ready", "ready", "ready", "no"],
          [f"{p}-SD", None, None, None, "SEAL", "Replace pump mechanical seal", pump, 6, 2, 0, "mech.sup@demo.example.com", "ISO",
           "ready", "partial", "not_ready", "yes"],
          [f"{p}-SD", None, None, None, "FAN", "Fan belts and bearings", fan, 5, 1, 2, "mech.sup@demo.example.com", "ISO",
           "partial", "partial", "not_ready", "yes"],
          [f"{p}-SD", None, None, None, "FILL", "Refill, vent and test run", line, 3, 2, 0, "mech.sup@demo.example.com", "SEAL,FAN",
           "not_required", "not_required", "not_required", "no"]])
    save(os.path.join(d, "11_users.xlsx"), "users",
         ["full_name", "email", "role", "department_code", "trade", "employee_no", "hourly_rate", "reset_password", "old_email"],
         [[f"Training Technician {g}A", f"trn{g}.tech.a@demo.example.com", "technician", "UTIL", "Mechanical", f"T{g}01", 60, None, None],
          [f"Training Technician {g}B", f"trn{g}.tech.b@demo.example.com", "technician", "UTIL", "Electrical", f"T{g}02", 60, None, None],
          [f"Training Supervisor {g}", f"trn{g}.sup@demo.example.com", "mech_supervisor", "UTIL", "Mechanical", f"T{g}03", 80, None, None]])


def readme() -> None:
    with open(os.path.join(OUT, "README.txt"), "w", encoding="utf-8") as f:
        f.write(
            "PlantPulse – import training kit (public demo, sample data)\n\n"
            "One folder per group. Each group imports ITS OWN folder only, in the order of the numbers:\n"
            " 00 practice: Preview only (Assets > Import) and find the five mistakes – do not fix and import it\n"
            " 01 equipment (Assets > Import)                  02 spare parts (Spare parts > Import)\n"
            " 03 PM plans (Preventive maintenance > Import plan)  04 lubrication (Lubrication > Import plan)\n"
            " 05 condition monitoring (Condition monitoring > Import plan)\n"
            " 06 past readings (Condition monitoring > Import readings history)\n"
            " 07 work order history and 08 spare parts history (Administration > Import)\n"
            " 09 work plan for next week (Work orders > Import)   10 shutdown (Shutdowns > Import)\n"
            " 11 users (Administration > Users > Import users (Excel))\n\n"
            "Always Preview first; import only when the preview shows 0 errors. The demo goes back to its sample data every night,\n"
            "so the same kit can be used again the next day.\n")


os.makedirs(OUT, exist_ok=True)
for g in range(1, GROUPS + 1):
    kit(g)
readme()
print("ok", GROUPS, "groups in", OUT)
