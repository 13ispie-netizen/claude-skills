#!/usr/bin/env python3
"""Add live cost math to a QuickBooks Time "Timesheet Detail by Employee" export.

Edits the workbook in place: hours/cost/date/period columns (L-O), fixed running
totals and section totals, and a summary block split at --split-date.
Formulas are plain arithmetic/SUM/SUMIFS only, so they recalculate in Numbers
and Excel alike (no TEXT()).

Prints one JSON object to stdout: per-budget-column totals for each period,
the FY total, the report end date, and any problems. Read only that output.

Usage: build_labor_cost.py FILE --split-date YYYY-MM-DD [--rate 34]
"""
import argparse, datetime as dt, json, re, sys

try:
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.workbook.properties import CalcProperties
except ImportError:
    sys.exit("openpyxl missing: create a venv and `pip install openpyxl`, then rerun with that python.")

# Export section header (substring) -> budget-sheet column. Order matters: first match wins.
SECTION_MAP = [
    ("NY FM/RAL Design Build", "RAL/MT"),
    ("NY Community Workshops", "SP WKSP"),
    ("A+A", "Polo Grounds"),  # blank-project entries land in the A+A section
]
BUDGET_COLS = ["RAL/MT", "SP WKSP", "Polo Grounds"]
B = Font(bold=True)


def budget_col(section):
    for key, col in SECTION_MAP:
        if key in section:
            return col
    return None


def parse_end_date(title):
    # e.g. "September 1-December 1, 2026"
    m = re.search(r"-\s*([A-Za-z]+ \d{1,2}, \d{4})\s*$", title or "")
    return dt.datetime.strptime(m.group(1), "%B %d, %Y").date() if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--split-date", required=True, help="last date already in the budget sheet")
    ap.add_argument("--rate", type=float, default=34)
    a = ap.parse_args()
    split = dt.date.fromisoformat(a.split_date)

    wb = openpyxl.load_workbook(a.file)
    ws = wb.active
    problems = []
    end = parse_end_date(ws["A3"].value)
    if not end:
        problems.append(f"Could not read report end date from A3: {ws['A3'].value!r}")

    # Header cells
    ws["L2"], ws["M2"] = "Hourly rate", a.rate
    ws["N2"], ws["O2"] = "Period 1 ends", f"=DATE({split.year},{split.month},{split.day})"
    ws["L2"].font = ws["N2"].font = B
    ws["M2"].number_format = "$#,##0.00"
    ws["O2"].number_format = "mm/dd/yyyy"
    ws["F5"] = "Running Total (hrs)"
    for c, h in zip("LMNO", ["Hours", "Cost", "Date", "Period"]):
        ws[f"{c}5"], ws[f"{c}5"].font = h, B
    ws["P5"] = None  # retired "Budget column" helper, if a previous run added it

    p1 = f"Thru {split.month}/{split.day}"
    nxt = split + dt.timedelta(days=1)
    p2 = f"{nxt.month}/{nxt.day}-{end.month}/{end.day}" if end else "After split"

    sections, cur, totals_check = [], None, {c: [0.0, 0.0] for c in BUDGET_COLS}
    for r in range(6, ws.max_row + 1):
        a_val, e_val = ws[f"A{r}"].value, ws[f"E{r}"].value
        if a_val and str(a_val).startswith("Total for"):
            if cur:
                cur["total"] = r
                sections.append(cur)
            cur = None
        elif a_val and not str(a_val).startswith(" "):
            col = budget_col(str(a_val))
            if not col:
                problems.append(f"Unmapped project section: {a_val}")
            cur = {"name": str(a_val), "col": col, "start": r + 1, "rows": []}
        elif cur is not None and ws[f"B{r}"].value and isinstance(e_val, str) and ":" in e_val:
            E = f"E{r}"
            ws[f"L{r}"] = f'=VALUE(LEFT({E},FIND(":",{E})-1))+VALUE(MID({E},FIND(":",{E})+1,2))/60'
            ws[f"M{r}"] = f"=L{r}*$M$2"
            ws[f"N{r}"] = f"=DATE(RIGHT(C{r},4),LEFT(C{r},2),MID(C{r},4,2))"
            ws[f"O{r}"] = f'=IF(N{r}<=$O$2,"{p1}","{p2}")'
            ws[f"L{r}"].number_format = "0.00"
            ws[f"M{r}"].number_format = "$#,##0.00"
            ws[f"N{r}"].number_format = "mm/dd/yyyy"
            ws[f"P{r}"] = None
            cur["rows"].append(r)
            # independent check in Python
            h, m = map(int, e_val.split(":"))
            mo, d, y = map(int, ws[f"C{r}"].value.split("/"))
            if cur["col"]:
                totals_check[cur["col"]][0 if dt.date(y, mo, d) <= split else 1] += (h + m / 60) * a.rate

    for s in sections:
        t, rows = s["total"], s["rows"]
        for i, r in enumerate(rows):
            ws[f"F{r}"] = f"=SUM(L${rows[0]}:L{r})"
            ws[f"F{r}"].number_format = "0.00"
        if rows:
            ws[f"L{t}"] = f"=SUM(L{rows[0]}:L{rows[-1]})"
            ws[f"M{t}"] = f"=SUM(M{rows[0]}:M{rows[-1]})"
        else:
            ws[f"L{t}"], ws[f"M{t}"] = 0, 0
        ws[f"E{t}"] = f"=L{t}"
        for c in "ELM":
            ws[f"{c}{t}"].font = B
            ws[f"{c}{t}"].number_format = "$#,##0.00" if c == "M" else "0.00"

    # Summary block, below the export's footer
    last = max((s["total"] for s in sections), default=ws.max_row)
    s0 = last + 8
    for r in range(s0, s0 + 12):
        for c in range(1, 7):
            ws.cell(r, c).value = None
    ws[f"A{s0}"], ws[f"A{s0}"].font = f"Summary: cost by budget column (${a.rate:g}/hr)", B
    for i, h in enumerate(["Budget column", f"{p1} (already in sheet)", f"{p2} (new row)", "FY total"]):
        ws.cell(s0 + 1, 2 + i, h).font = B
    for i, col in enumerate(BUDGET_COLS):
        r = s0 + 2 + i
        ws[f"B{r}"] = col
        parts = {p: [] for p in (p1, p2)}
        for s in sections:
            if s["col"] == col and s["rows"]:
                rng = f"{s['rows'][0]}:{{c}}{s['rows'][-1]}"
                for p in parts:
                    parts[p].append(f'SUMIFS(M{rng.format(c="M")},O{rng.format(c="O")},"{p}")')
        ws[f"C{r}"] = "=" + ("+".join(parts[p1]) or "0")
        ws[f"D{r}"] = "=" + ("+".join(parts[p2]) or "0")
        ws[f"E{r}"] = f"=C{r}+D{r}"
    tr = s0 + 5
    ws[f"B{tr}"] = "TOTAL"
    for c in "BCDE":
        ws[f"{c}{tr}"].font = B
    for c in "CDE":
        ws[f"{c}{tr}"] = f"=SUM({c}{s0 + 2}:{c}{s0 + 4})"
    for r in range(s0 + 2, tr + 1):
        for c in "CDE":
            ws[f"{c}{r}"].number_format = "$#,##0.00"
    ck = tr + 2
    ws[f"B{ck}"] = "Check: sum of project totals"
    ws[f"E{ck}"] = "=" + ("+".join(f"M{s['total']}" for s in sections) or "0")
    ws[f"E{ck}"].number_format = "$#,##0.00"
    ws[f"B{ck + 1}"] = "Check: matches FY total?"
    ws[f"E{ck + 1}"] = f'=IF(ROUND(E{ck}-E{tr},2)=0,"OK","MISMATCH")'

    for c, w in zip("LMNO", [8, 11, 12, 13]):
        ws.column_dimensions[c].width = w
    wb.calculation = CalcProperties(fullCalcOnLoad=True)
    wb.save(a.file)

    out = {
        "report_end": end.isoformat() if end else None,
        "split_date": split.isoformat(),
        "periods": [p1, p2],
        "by_column": {c: {"prior": round(v[0], 2), "new": round(v[1], 2), "fy": round(sum(v), 2)}
                      for c, v in totals_check.items()},
        "fy_total": round(sum(sum(v) for v in totals_check.values()), 2),
        "entries": sum(len(s["rows"]) for s in sections),
        "summary_row": s0,
        "problems": problems,
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
