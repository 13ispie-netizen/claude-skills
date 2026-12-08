---
name: ny-pm-labor-cost
description: Add the NY project managers' labor cost (Abri, Lauren, Yuna at $34/hr) to the "26-27 NY PM Budget Update" Google Sheet from a QuickBooks Time "Timesheet Detail by Employee" export. Adds the math to the export as live formulas, splits cost by project (RAL/MT, SP WKSP, Polo Grounds) for the period since the sheet's last row, checks it against the full fiscal year, and adds one new row to the sheet. Use whenever Erin says "NY PM hours", "NY labor cost", "update the NY PM budget", "add the new PM costs", or drops a new timesheet export in the Fy27 NY Employee Hours folder.
---

# NY PM Labor Cost

Erin exports the hours; the scripts do the math and the sheet write. Read only the scripts' JSON output, never dump the workbook into context.

## Fixed facts
- **Export folder:** `HR HQ/Fy27 NY Employee Hours/` (local, under the Cowork Playground folder). Erin exports **Timesheet Detail by Employee** from QuickBooks Time covering **fiscal year start (9/1) through the latest approved timesheet date**. No connector can pull it: if there's no new export, ask her for it.
- **Rate:** $34/hr, all three PMs.
- **Mapping is by the project section the entry is filed under**, never the description: NY FM/RAL Design Build → RAL/MT; NY Community Workshops → SP WKSP; A+A (blank project) → Polo Grounds. Erin fixes miscoded entries herself before exporting.
- **Sheet:** "26-27 NY PM Budget Update" (ID in `scripts/update_budget_sheet.py`). Table header row has Date | RAL/MT | SP WKSP | Polo Grounds | total; TOTAL row below; F-column TOTAL must equal the FY total.
- Each run adds **one row covering only the time since the sheet's last date**. The export still covers the whole FY so the existing rows can be checked against it.

## Steps
Scripts need `openpyxl` (if missing, make a venv in a scratch folder and `pip install openpyxl`) and the `gws` CLI.

1. **Find the export.** Newest `.xlsx` in the export folder. Rename it `YYMMDD_NY-employee-hours.xlsx` (YYMMDD = report end date) unless Erin already named it.
2. **Get the split date** (re-reads the live sheet):
   `python3 scripts/update_budget_sheet.py` → `{"last_date_in_sheet": ...}`
3. **Add the math to the export:**
   `python3 scripts/build_labor_cost.py FILE --split-date LAST_DATE > summary.json`
   Adds Hours, Cost, Date, Period columns (L–O), fixes running and section totals, adds a summary block with an OK/MISMATCH check. Formulas avoid `TEXT()` so they work in Numbers. If `problems` is non-empty (e.g. an unmapped project), stop and ask Erin.
4. **Dry run the sheet update:** `python3 scripts/update_budget_sheet.py --summary summary.json`
   If `existing_rows_vs_export` isn't `OK`, the sheet's rows don't match the export: show Erin the numbers and ask before writing. Never overwrite an existing row without her yes.
5. **Write:** same command with `--apply`. It fills the first empty row above TOTAL, or inserts a row and widens the TOTAL sums. Confirm `f_total_matches_fy` is true.
6. **Report to Erin** (bullets, no paragraphs): the new row's amounts per column, FY total, F-column total, link to the sheet, path to the Excel file.
