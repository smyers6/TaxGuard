# TaxGuard v3.0 workflow

**Synthetic calendar 2025 US federal lab — not for filing.** Run from repository root. The v2 CLI and corporate engine are unchanged. Install dependencies with `python -m pip install -r requirements.txt` in an isolated virtual environment. Start the local app with `python -m taxguard.local_app`, then open http://127.0.0.1:8765. Close with Ctrl+C. The app accepts only the documented synthetic template files, not arbitrary documents. It does not transmit data or retain engagements after requests. It is a local demo, not a multi-user service. Do not bind it to a public interface.

## Source-to-return example

1. Inspect `data/v3/engagements/FIC-V3-01.json` and `data/v3/documents/synthetic-w2.pdf` (synthetic labeled template, not official W-2). Copy only one format of the example into an otherwise empty local directory. The five copies are for format-parity testing; different-format copies with the same ID require reconciliation.
2. Run `python -m taxguard.v3 data/v3/engagements/FIC-V3-01.json --out output/v3-demo`. To use actual extracted fields instead of the embedded documents, add `--documents <directory>`.
3. Read `engagement.json`, `return-lines.csv`, `workpapers.xlsx`, `client-questions.txt` and `handoff.md`. For 60,000 wages, 6,000 withholding and confirmed simple single-filer scope, taxable income is 44,250 and the verified 2025 table amount is 5,075. The difference is 925. These are synthetic partial form lines, not a final return.
4. If the taxable-income band is absent from the transcribed subset or whole-dollar inputs are not confirmed, line 16 remains unpopulated; the separate bracket estimate is explicitly not the official table. Additional deductions, credits and taxes, unconfirmed facts, or complex income block supported return totals.
5. Exact duplicate byte content is excluded; conflicting IDs block; a corrected document requires the `corrects` reference and a matching `confirmed_corrections` mapping in the engagement. The original remains in the document register, and the corrected source has its own field provenance. Equal amounts on distinct document IDs are not sufficient proof of duplication. Review the document roster independently.

## Synthetic input template

UTF-8 text/PDF text uses one `key=value` per line; CSV/XLSX uses `field,value` rows (XLSX worksheet named `Document`); JSON uses the same keys. Required `synthetic=true`, `id=DOC-...`, `client=FIC-...`, `type`, `year=2025`. W-2 fields are `box.1` (wages), `box.2` (withholding), `box.3` (Social Security wages). The machine-readable PDF must have exactly one page and no interactive fields. 1099-INT `box.1`, `box.4`; 1099-DIV `box.1a`, `box.1b`, `box.4`; 1099-NEC `box.1`; expense-summary `box.expenses` with explicit `deductibility_confirmed=true`; estimated-payments `box.payments`. Dollar fields require nonnegative amounts, with no more than two decimal places. Unknown fields, unsupported layouts, encrypted PDF, malformed document, formula cells, unconfirmed correction, year mismatch or inconsistent ID are rejected or held. No OCR or arbitrary-layout extraction. No SSNs, addresses or genuine records. Template fields do not prove source authenticity.

## Independent checks

`review_result` independently adds source income and payment fields, checks AGI and standard deduction arithmetic, balances payment/refund/due relationships, checks line uniqueness, verifies source references and tests the tax-table lookup against transcribed bands. The corporate review checks taxable-income reconciliation and the 21% regular-tax calculation. These are independent arithmetic checks, not an independent legal opinion or second tax preparation engine. Source dependencies and a hash of calculation inputs are recorded. The engine does not persist a version history; compare separately saved packages. Review notes are open findings, not an approval workflow.

## Additional supporting schedules

`taxguard.schedules.capital_schedule`, `rental_schedule`, `allocate` operate on explicitly confirmed fictional 2025 scope. These calculate source-level gains by holding period, rental net before limitations, or allocations of nonnegative separately verified items under constant ownership. No final taxpayer-level treatment is asserted. See support matrix. `taxguard.v3.rollforward` creates proposed opening values pending reconfirmation; `compare_deduction` compares supplied deduction scenarios using bracket estimates, not a tax recommendation. Both are Python utilities, not full dashboard pages. `taxguard.interchange.import_review` verifies the AuditGuard interchange. See the integration guide.

## Tax research and client handoff

The reusable Agent Skill can help identify an issue, relevant tax year and source, missing facts, proposed research approach, preliminary reasoning and reviewer status. Cite primary authority for legal conclusions and distinguish IRS explanatory materials. No live research engine, autonomous email or sign-off is included. The output handoff and questions are draft text only. Agent execution is not validated. The implementation is a local educational prototype.
