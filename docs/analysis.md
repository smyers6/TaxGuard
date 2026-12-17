# TaxGuard analysis workspace

This branch extends the existing 27-case browser lab with an independent company editor. Select **Explore live demo** to open fictional Northline Supply. Use the TaxGuard wordmark to return to the home page. The individual example and case library still run the original 2025 Python preparation functions.

## Five-minute demonstration

1. In Tax analysis trace $120,000 of pretax income through a $4,000 permanent addition and $10,000 temporary deduction to $114,000. The example shows $23,940 of regular tax and a $3,940 balance.
2. In Tax planning increase operating expense by $10,000. The saved example produces $21,840 of regular tax. Scenarios store changes relative to the current baseline. They recalculate when the inputs change.
3. In Journal entries enter a fictional date in 2025, description and reference. Debit operating expenses and credit current assets for the same amount. Inspect the preview before posting. A revision deactivates the old entry and adds a new entry. Reversal swaps the sides. Undo and restore change the active flag.
4. Download PDF or Excel in Reports. Only applied inputs are exported. Save project stores an editable copy. Open it through Saved projects after a refresh.
5. To test import, choose New company and select Northline-Ledger.xlsx. Review each mapping, verify rows, and apply. Confirm assumptions in Settings after checking the data. Review flags remain visible even if acknowledged.

## Accounting model

The new worker routes call lab.py and intake.py. The model uses the original engine's money validation, decimal rounding, calendar checks, versioned corporate rate and separate supporting schedules. It provides a simplified independent estimate. It does not apply all the original case engine's eligibility tests to arbitrary statements. The original case workflow remains available separately.

A positive expense reduces pretax income. Cash flows and tax differences are signed. The trial balance is a closing summary of six balance-sheet groups. Enter equity inclusive of closing income. New book income changes are closed to retained earnings. Cash flows are supplied separately. Entries do not infer cash classifications. Books-only entries assume a permanent offset. Tax-only entries use the change in pretax income from the selected accounts and do not change book balances. The journal supports one debit and one credit per entry. Subaccounts aggregate under fixed reporting groups. The original column represents current source balances before active entries. Changes to source data update that baseline. The workbook retains original extracted text. The log is editable local history, not an audit certification.

Review-readiness starts at 100, subtracting 20 per blocker and 5 per review item to a minimum of zero. It measures these internal checks only. Review all classifications, supporting evidence, assumptions and omitted values. Confirmed nonrequired omissions are modeled as zero. A blank unsupported tax result never means tax is zero.

## Scope and references

- [2025 Form 1120 instructions](https://www.irs.gov/pub/irs-pdf/i1120.pdf) inform the regular corporate rate applied to confirmed nonnegative income after supplied differences. See config/tax_rules_2025.json. No M-1 or M-3 is filed.
- [2025 Schedule SE](https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf) informs the simplified sole proprietor estimate for one active owner with no other wages or special rules and at most $200,000 modeled profit. This is SE tax only.
- [Apple 2025 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm) and [Microsoft 2025 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017025100235/msft-20250630.htm) informed comparative periods, units, sales and cash-flow groupings. The templates are simplified and original.
- The 2024 column is for comparison. No 2024 or 2026 liability. Unsupported state and foreign taxes, owner income tax, compensation and distributions, payroll, retirement elections, credits, special depreciation, section 179, 199A, NOL, interest limits, deferred tax and multiyear forecasting require separate analysis. State notes are a checklist. No automatic entity recommendation. The existing restricted depreciation example is FIC-ENG-19. Capital gain and fixed owner allocations in Workpapers are standalone exercises.

## Inputs and limits

The local importer accepts UTF-8 comma-delimited text, XLSX and text PDFs up to 3 MB, 25 PDF pages, 1,600 rows and 450 values per file. Spreadsheet limits include 16 MB expanded size, 500 archive entries and 300 columns. It reads populated coordinates including merged header anchors and keeps original lines and notes. Header, unit, label and period recognition is heuristic. Blank cells, complex stacked headers, footnotes and PDF layouts may need manual correction. Formula text requires manual amounts. Exclude irrelevant rows explicitly. No OCR, macro processing, external retrieval or automated validation of every source field. Only use controlled synthetic examples. PDF reports use a compact WinAnsi layout, so some international characters can be replaced.

## Quality checks

Install the original test dependencies with `python -m pip install -r requirements-web-test.txt playwright`. Run `python -m unittest discover` and `python -m unittest discover -s web_tests`. The recorded result was 127 core plus 14 restored web, 6 existing browser API and 19 new analysis tests, 166 passed. A FastAPI test dependency issued a deprecation warning. All 20 original evaluation cases matched via `python -m evals.v3_eval`.

Set CHROME to your Chromium executable and PYTHONPATH to the repository root. After building, run `OFFLINE=1 python web_tests/check_ui.py` and `python web_tests/check_lab.py` in a POSIX shell. The latter exercises 15 views at 320, 390, 768 and 1440 CSS pixels, imports all three formats, tests settings and project deletion, and reads exported amounts. The edited scenario returned $133,000 taxable and $27,930 regular corporate tax in a 5-page PDF and 13-sheet workbook. Files vary with the case. Browser testing used headless Chromium 138. See lighthouse-summary.json for a single mobile simulation of the local static landing page. Scores do not measure the time until Python is ready, real devices, a public deployment or complete accessibility.

Use only dist as the static web root. No public site or production security validation is implied. For a review, compare feature/analysis-lab against feature/ledger-workspace before opening any pull request. No merge required to use the portable build.
