---
name: monthly-cash-flow-update
description: Roll A+A's FY budget workbook forward each month -- duplicate the latest "updated cash flow" Google Sheet into that month's board meeting folder, replace projections with QBO cash-basis actuals through the end of the prior month, re-apply the over/under-projection coloring, verify it ties to QBO, then recommend (never make without permission) edits to future months and to the Fundraising Plan tab. Use whenever Erin says "update the cash flow", "monthly cash flow update", "put actuals in the budget", "roll the budget forward", or "cash flow for the board meeting".
---

# Monthly Cash Flow Update

Work from the Finance + Bookkeeping HQ. Load its `MEMORY.md` first. Use the `gws` CLI for every Google file. Numbers are exact, to the cent; never estimate and present it as actual.

## Fixed links

| Item | ID |
| :--- | :--- |
| Board meetings parent folder | `1bemQltpMkHIlZhPPaL_U9kTUeO0qNJho` |
| Standalone Fundraising Plan (source for step 8b) | `1I8O-F1OeCwN9Iv6B3nh3JP_r6Bggq_y7aDrrBtEcrmk`, tab `Fundrasing Plan` |
| Projected tab (comparison) | `FY Projected Cash Flow (All Programs)` |

Folder layout: parent → `FY YY-YY` folder (FY = Sept 1 – Aug 31; names vary in spacing, e.g. `FY 26 -27 `) → meeting folder `YYMMDD` or `YYMMDD_<label>`.

## 1. Duplicate the workbook

1. Find the most recent `YYMMDD_updated cash flow` (search Drive by name; newest `modifiedTime`). If Erin names a file, use that.
2. Pick the FY folder for today's date. Create it (`FY YY-YY`) if missing.
3. Pick the meeting folder for the next board meeting (next "A+A Board Check-In" calendar event). Create `YYMMDD` if missing.
4. Copy the workbook there as `YYMMDD_updated cash flow` (today's date).
5. Rename the Actual tab to `MM/DD/YY Actual Cash Flow (All Programs)` (today).
6. Save the new link to Finance + Bookkeeping HQ `MEMORY.md` → Reference Links.

## 2. Get the exports (cash basis, through end of prior month)

The QBO connector can't pull a cash-basis P&L, so Erin exports. Ask her to drop these into `Finance + Bookkeeping HQ/<Mon YYYY> Cash Flow Update/` and wait:

- QBO **Profit and Loss, cash basis, by month**, FY start → last day of prior month
- Squarespace donations CSV (same dates)
- QBO Transaction Report for Individual + Corporate Contributions (to catch reclassifications)

Parse .xlsx with stdlib `zipfile` (no openpyxl needed). Read every row.

## 3. Map accounts to rows

Use [references/account-map.md](references/account-map.md). Pull per-person PM pay with `qbo_payroll_get_payslips` by pay date. Show Erin **only lines that don't match the table**, as a short table, and wait for her answer on those. Don't re-show lines that map cleanly.

## 4. Write the closed months

- **Only months that have fully ended.** Never write the current month. Leave current and future months as projections.
- Hardcode the actual values over the projection formulas, month columns L (Sep) → W (Aug). Leave the starting balance, Total column J and summary formulas alone.
- Re-read the live tab right before writing (Erin may have inserted rows). Locate rows by label, never by remembered row number. "Pledges" rows have their label in column D.
- Income is net of Stripe fees, because that's what lands in the bank.

## 5. Coloring

Conditional rules copy with the file, so normally nothing to do. Run the script only if rows were added/renamed or the colors look wrong:

```
python3 scripts/apply_coloring.py <spreadsheetId> "MM/DD/YY Actual Cash Flow (All Programs)"
```

Rules (text color, vs the projected tab, matched by row label): expenses >10% over = red, >10% under = green; income, Gross Income and Balance reversed; an income row plus its Pledges row is compared together; covers Total J and all months L–W. Other conditional formats (runway backgrounds) are left alone.

## 6. Squarespace check (no edits)

Compare Squarespace gifts to QBO deposits for the closed months. Differences should be Stripe fees (3.4% + $0.30 per gift) and timing. List anything that isn't; edit nothing.

## 7. Verify

Each closed month's Total Income, Total Expense and Net tie to the QBO export to the cent. Report as a table: tied / didn't tie / unexplained difference. Never bury a gap.

## 8. Recommendations (ask before changing anything)

Make recommendations only. Edit nothing in this step until Erin approves each one.

**8a. Future months.** Compare actuals to the projection and flag future-month lines worth changing, for example:
- A budget line now over- or under-spent, so remaining months should be respread (e.g. PM NY: remaining annual budget ÷ remaining months, not counting what's already paid).
- Payroll timing shifts (the 10th/25th schedule moves pay into different months).
- Recurring costs running steadily above/below projection (insurance, software, transportation).
- Income expected per the Fundraising Plan that isn't in the projection month it will land in.

Give each as: row, months, current → proposed, one-line reason.

**8b. Fundraising Plan tab.** Read the standalone Fundraising Plan (link above) and the new workbook's Fundraising Plan tab. Recommend updates so the tab matches reality:
- Gifts received in closed months marked Completed at their after-fee amount; monthly recurring givers count as Grassroots donors.
- Closed/Pledged total matches the cash flow's Pledges + Earned total exactly; Remaining matches the cash flow's remaining-to-goal cell. Explain any gap (usually Stripe fees or interest).
- Discounted formulas: use `ARRAYFORMULA(SUM(IF(ISNUMBER(date)*(date in quarter), IFERROR(amount*probability,0),0)))` so text in a column can't break them.
- Asks with past or impossible dates.

Present both lists, then wait. Apply only what she approves.

## Output to Erin

Questions first, bullets and bold, short. Then: new file link, what tied, gaps, and the two recommendation lists.
