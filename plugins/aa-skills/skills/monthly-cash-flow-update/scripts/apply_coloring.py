#!/usr/bin/env python3
"""Re-apply the over/under-projection text coloring to an Actual Cash Flow tab.

Usage: python3 apply_coloring.py <spreadsheetId> "<actual tab title>" [--projected "<projected tab title>"]

Finds rows by label (column C), removes this script's own earlier rules (any custom
formula that references the projected tab), and adds the six rules fresh. Leaves all
other conditional formatting (runway backgrounds etc.) untouched.
"""
import json, subprocess, sys

def gws(*args):
    r = subprocess.run(["gws", *args], capture_output=True, text=True)
    out = r.stdout[r.stdout.find("{"):]
    if r.returncode != 0:
        sys.exit(r.stderr or r.stdout)
    return json.loads(out) if out.strip() else {}

sid, tab = sys.argv[1], sys.argv[2]
proj = sys.argv[sys.argv.index("--projected") + 1] if "--projected" in sys.argv else "FY Projected Cash Flow (All Programs)"

meta = gws("sheets", "spreadsheets", "get", "--params", json.dumps(
    {"spreadsheetId": sid, "fields": "sheets(properties(sheetId,title),conditionalFormats)"}))
sheet = next(s for s in meta["sheets"] if s["properties"]["title"] == tab)
gid = sheet["properties"]["sheetId"]

vals = gws("sheets", "spreadsheets", "values", "get", "--params", json.dumps(
    {"spreadsheetId": sid, "range": f"'{tab}'!C1:C300"})).get("values", [])
labels = {(r[0].strip() if r else ""): i for i, r in enumerate(vals)}  # 0-based row index
def row(name):
    if name not in labels: sys.exit(f"Row label not found: {name}")
    return labels[name]
inc_start = row("Income") + 1          # first income line
inc_end = row("Total Income")          # inclusive
gross = row("Gross Income")
exp_start = row("Expense") + 1
exp_end = row("Total Expense")
bal = row("Balance")

# Columns: J (index 9) = Total, L..W (11..22) = Sep..Aug
def rng(r0, r1):
    return [{"sheetId": gid, "startRowIndex": r0, "endRowIndex": r1 + 1, "startColumnIndex": 9, "endColumnIndex": 10},
            {"sheetId": gid, "startRowIndex": r0, "endRowIndex": r1 + 1, "startColumnIndex": 11, "endColumnIndex": 23}]
income_ranges = rng(inc_start, inc_end) + rng(gross, gross) + rng(bal, bal)
expense_ranges = rng(exp_start, exp_end)

P = f"'{proj}'"
def lab(o): return f'TRIM(INDIRECT("C"&(ROW()+{o}))&INDIRECT("D"&(ROW()+{o})))'
def PR(o): return (f'IF(INDIRECT("C"&(ROW()+{o}))<>"",MATCH(INDIRECT("C"&(ROW()+{o})),INDIRECT("{P}!C1:C300"),0),'
                   f'MATCH(INDIRECT("D"&(ROW()+{o})),INDIRECT("{P}!D1:D300"),0))')
def PV(o): return f'IFERROR(N(INDEX(INDIRECT("{P}!A1:W300"),{PR(o)},COLUMN())),0)'
def cell(o): return f'N(INDIRECT(ADDRESS(ROW()+{o},COLUMN())))'
def isnum(o): return f'ISNUMBER(INDIRECT(ADDRESS(ROW()+{o},COLUMN())))'
def over(v, pv): return f'IF({pv}>0,{v}>{pv}*1.1,{v}>{pv})'
def under(v, pv): return f'{pv}>0,{v}<{pv}*0.9'

# Earned row (not "Pledges"): value = cell + next row if next row is Pledges
earned_v = f'({cell(0)}+IF({lab(1)}="Pledges",{cell(1)},0))'
earned_base = f'{lab(0)}<>"Pledges",{isnum(0)},ISNUMBER({PR(0)})'
# Pledge row: value = previous row + this row, vs previous row's projection
pledge_v = f'({cell(-1)}+{cell(0)})'
pledge_base = f'{lab(0)}="Pledges",{isnum(0)},ISNUMBER({PR(-1)})'
# Expense rows
exp_v = cell(0)
exp_base = isnum(0)

RED = {"red": 0.8}
GREEN = {"red": 0.09019608, "green": 0.5019608, "blue": 0.21960784}
def rule(formula, color, ranges):
    return {"addConditionalFormatRule": {"index": 0, "rule": {"ranges": ranges, "booleanRule": {
        "condition": {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": "=" + formula}]},
        "format": {"textFormat": {"foregroundColor": color}}}}}}

new = [
    rule(f'AND({earned_base},{over(earned_v, PV(0))})', GREEN, income_ranges),
    rule(f'AND({earned_base},{under(earned_v, PV(0))})', RED, income_ranges),
    rule(f'AND({pledge_base},{over(pledge_v, PV(-1))})', GREEN, income_ranges),
    rule(f'AND({pledge_base},{under(pledge_v, PV(-1))})', RED, income_ranges),
    # expenses: over = red, under = green; unmatched rows (no projection) red if > 0
    rule(f'AND({exp_base},{over(exp_v, PV(0))})', RED, expense_ranges),
    rule(f'AND({exp_base},{under(exp_v, PV(0))})', GREEN, expense_ranges),
]

old = [i for i, r in enumerate(sheet.get("conditionalFormats", []))
       if proj in json.dumps(r)]
reqs = [{"deleteConditionalFormatRule": {"sheetId": gid, "index": i}} for i in sorted(old, reverse=True)] + new
gws("sheets", "spreadsheets", "batchUpdate", "--params", json.dumps({"spreadsheetId": sid}),
    "--json", json.dumps({"requests": reqs}))

print(f"Removed {len(old)} old coloring rules, added {len(new)}. "
      f"Income rows {inc_start+1}-{inc_end+1}, Gross {gross+1}, Expenses {exp_start+1}-{exp_end+1}, Balance {bal+1}.")
