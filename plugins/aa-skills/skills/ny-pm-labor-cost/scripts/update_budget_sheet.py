#!/usr/bin/env python3
"""Add one labor-cost row to the "26-27 NY PM Budget Update" Google Sheet via the gws CLI.

Reads the live table (header row has "Date"), checks the rows already there
against the export's "prior" totals, then writes the new row in the first empty
row above TOTAL, inserting a row (and widening the TOTAL sums) if none is free.

Default is a dry run that prints JSON. Pass --apply to write.

Usage: update_budget_sheet.py --summary summary.json [--sheet-id ID] [--apply]
  summary.json = stdout of build_labor_cost.py
"""
import argparse, json, subprocess, sys

DEFAULT_ID = "1vNZKahSH01cb-bAFqBFiLao7DVLrnSrffbS2tbIN6j0"
TAB = "Sheet1"
COLS = ["RAL/MT", "SP WKSP", "Polo Grounds"]  # sheet columns C, D, E; F = total


def gws(*args, body=None):
    cmd = ["gws", *args] + (["--json", json.dumps(body)] if body is not None else [])
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"gws failed: {out.stderr.strip()}")
    txt = out.stdout[out.stdout.find("{"):]
    return json.loads(txt)


def num(v):
    try:
        return float(str(v).replace("$", "").replace(",", ""))
    except ValueError:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", help="omit to just print the last date already in the sheet")
    ap.add_argument("--sheet-id", default=DEFAULT_ID)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sid = a.sheet_id

    vals = gws("sheets", "spreadsheets", "values", "get", "--params", json.dumps(
        {"spreadsheetId": sid, "range": f"{TAB}!A1:F200", "valueRenderOption": "UNFORMATTED_VALUE"}))["values"]
    hdr = next(i for i, r in enumerate(vals) if len(r) > 1 and r[1] == "Date")
    heads = vals[hdr][2:5]
    if heads != COLS:
        sys.exit(f"Unexpected sheet columns {heads}; expected {COLS}. Stop and ask Erin.")
    total_i = next(i for i in range(hdr + 1, len(vals)) if len(vals[i]) > 1 and vals[i][1] == "TOTAL")
    data = range(hdr + 1, total_i)
    filled = [i for i in data if len(vals[i]) > 1 and vals[i][1] not in ("", None)]
    if not a.summary:
        import datetime as dt
        last = vals[max(filled)][1] if filled else None
        if isinstance(last, (int, float)):  # sheet serial date
            last = (dt.date(1899, 12, 30) + dt.timedelta(days=int(last))).isoformat()
        print(json.dumps({"last_date_in_sheet": last}))
        return
    s = json.load(open(a.summary))
    existing = {c: round(sum(num(vals[i][2 + k]) if len(vals[i]) > 2 + k else 0 for i in filled), 2)
                for k, c in enumerate(COLS)}
    prior = {c: s["by_column"][c]["prior"] for c in COLS}
    mismatches = {c: {"sheet": existing[c], "export": prior[c]} for c in COLS if abs(existing[c] - prior[c]) > 0.005}

    target = (max(filled) + 1) if filled else hdr + 1  # 0-based
    insert = target >= total_i
    row = target + 1  # 1-based sheet row
    end = s["report_end"]
    new = [s["by_column"][c]["new"] for c in COLS]
    plan = {"header_row": hdr + 1, "total_row": total_i + 1 + (1 if insert else 0), "new_row": row,
            "insert_row": insert, "values": dict(zip(COLS, new)), "date": end,
            "existing_rows_vs_export": "OK" if not mismatches else mismatches}
    if not a.apply or mismatches:
        print(json.dumps(plan, indent=1))
        if mismatches:
            print("Existing rows don't match the export's prior period. Stop and ask Erin before writing.")
        return

    if insert:
        gws("sheets", "spreadsheets", "batchUpdate", "--params", json.dumps({"spreadsheetId": sid}), body={
            "requests": [{"insertDimension": {"range": {"sheetId": 0, "dimension": "ROWS",
                                                        "startIndex": total_i, "endIndex": total_i + 1},
                                              "inheritFromBefore": True}}]})
    first, tot = hdr + 2, total_i + 1 + (1 if insert else 0)
    y, m, d = end.split("-")
    data_upd = [{"range": f"{TAB}!B{row}:F{row}",
                 "values": [[f"{int(m)}/{int(d)}/{y[2:]}", *new, f"=SUM(C{row}:E{row})"]]}]
    if insert:
        data_upd.append({"range": f"{TAB}!C{tot}:F{tot}", "values": [[
            f"=SUM(C{first}:C{tot - 1})", f"=SUM(D{first}:D{tot - 1})",
            f"=SUM(E{first}:E{tot - 1})", f"=SUM(F{first}:F{tot - 1})"]]})
    gws("sheets", "spreadsheets", "values", "batchUpdate", "--params", json.dumps({"spreadsheetId": sid}),
        body={"valueInputOption": "USER_ENTERED", "data": data_upd})
    after = gws("sheets", "spreadsheets", "values", "get", "--params", json.dumps(
        {"spreadsheetId": sid, "range": f"{TAB}!F{tot}", "valueRenderOption": "UNFORMATTED_VALUE"}))
    plan["f_total_after"] = after.get("values", [[None]])[0][0]
    plan["f_total_matches_fy"] = abs(num(plan["f_total_after"]) - s["fy_total"]) < 0.005
    print(json.dumps(plan, indent=1))


if __name__ == "__main__":
    main()
