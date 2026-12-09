# Preparation workflow v2.0.0

Synthetic 2025 US federal engagements only. The original corporate CLI remains unchanged. Use `python -m taxguard.preparation data/engagements/FIC-ENG-01.json --out output/engagement-01` from repository root. Output must not exist. Install dependencies from requirements.txt. Review the JSON, workbook and draft questions together. No filing, approval, communications or live client data.

The JSON contains a synthetic FIC identifier, year, explicit entity and filing status, scope_reviewed, special_issues, expected_documents, documents, and applicable eligibility attestations. Each document has a DOC identifier, type, year and normalized amounts. W-2 fields: wages, withholding, social_security_wages. 1099-INT: interest and withholding. 1099-DIV: ordinary_dividends, qualified_dividends, withholding. 1099-NEC: receipts. expense-summary: expenses and deductibility_confirmed. estimated-payments: payments. Amounts are decimal strings with at most two fractional digits. IDs must be unique within the engagement; source IDs are not proof of completeness. Corrected documents block preparation until reconciled. See the fixtures for examples. The template parser accepts explicit key=value fields only; it does not extract arbitrary tax PDFs. The existing corporate engine supports structured JSON/CSV/XLSX inputs; the new engagement CLI accepts JSON only.

Individual scope: ordinary wages, interest and nonqualified dividends; basic standard deduction with explicit eligibility and special-issue review. Bracket estimates below $100,000 differ from IRS tax-table amounts. No Form 1040 line 16 or final refund/balance lines are populated. Schedule C and SE calculations are partial and held for QBI and additional review. Corporate workflow invokes the preserved engine and maps taxable income and regular tax only. All forms are partial worksheets, not official IRS PDFs. No state calculations, partnership/S corporation calculations, actual document scanning, OCR, credit or preferential-rate calculations. Tax planning, deadlines, extensions and complex deductions require research; not automated. Prior-year variance compares only supplied amounts and never rolls forward elections. The document checklist is user supplied rather than independently comprehensive.

## Sources reviewed
- 2025 rate thresholds: https://www.irs.gov/irb/2024-45_IRB (Rev. Proc. 2024-40; standard deductions superseded).
- Updated 2025 standard deductions: https://www.irs.gov/irb/2025-45_IRB (Rev. Proc. 2025-32, section 3.01).
- 1040 instructions and tax table/worksheet distinction: https://www.irs.gov/instructions/i1040gi
- SE limits and scope: https://www.irs.gov/instructions/i1040sse and https://www.irs.gov/publications/p334
- Corporate rate and return mapping: https://www.irs.gov/instructions/i1120
- Taxpayer data security: https://www.irs.gov/identity-theft-central/identity-theft-information-for-tax-professionals (links Publication 4557).
- Codex project skills: https://developers.openai.com/api/reference/cli

Sources consulted December 2026; no comprehensive legal verification or preparer compliance certification. All numbers require human review. Use synthetic records only. Never accept personal taxpayer identifiers. Keep outputs local and ignored by git; no external calls. Host AI privacy policies are separate.
