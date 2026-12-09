# Input contract
JSON accepts one object or an array of 1–2,000 objects. CSV has exactly one `record_json` column with one serialized JSON object per row. Excel uses the `Records` sheet with exactly one `record_json` text column, same encoding. These are intentionally nested-data transport formats, **not arbitrary trial-balance spreadsheets**. Formulas in input Excel are rejected. Use provided fixtures as templates. USD amounts are nonnegative decimal strings with at most two decimal places unless noted; after-tax book income and equity may be signed. Dates use YYYY-MM-DD. IDs are synthetic and unique within their scope.

| Entity field | Meaning |
|---|---|
| id, synthetic | Unique fictional company ID; synthetic must be true |
| year, entity, period_start, period_end, method | 2025, domestic_c_corp, 2025-01-01, 2025-12-31, accrual |
| scope_reviewed | Human attestation that special issues and completeness have been screened |
| special_issues | List: nol, credits, special_deductions, alternative_tax, foreign, consolidated, special_entity, uncertain_position; unknown issues also escalate |
| balance_sheet | End-of-year assets, liabilities, equity, must balance; only summarized balances |
| book_income | After-tax book income tied to all provided income and expense lines |
| estimated_payments, payments_documented | Regular-tax estimated payments and evidence flag |
| books_reconciled | Human attestation of source-book reconciliation |
| items | Complete income/expense ledger lines |
| assets | Complete register of supported first-year assets (empty if none) |

Each item: `id`, `kind` (income or expense), `category`, `amount`, `date`, `currency` (USD), `evidence` (synthetic reference), `documented`, `business_purpose`, `treatment_verified` (human attestation), and `asset_id` for depreciation. Optional `notes` are ignored. Income categories: `income`, `tax_exempt_interest`. Expense categories: `advertising`, `wages`, `rent`, `utilities`, `supplies`, `professional_fees`, `travel`, `insurance`, `repairs`, `meals`, `entertainment`, `fine`, `federal_tax`, `deferred_accrual`, `depreciation`. Other categories, including `interest`, `charity`, `capital_expenditure`, `research`, `inventory`, `related_party`, escalate. Ordinary expenses require confirmed current deductibility; meals require confirmed 50% treatment; fines/entertainment require confirmed nondeductibility; deferred accrual requires confirmed later deduction.

Each asset: `id`, `cost`, `book_depreciation`, `acquired`, `placed_in_service`, `class_years` (5 or 7), `class_verified`, `bonus_election_out_documented`, `section179` (false), `disposed` (false), `business_use_percent` (100), `listed_property` (false), `prior_depreciation` ("0.00"), `evidence`. Exactly one matching depreciation expense per asset. Only complete 2025 first-year Q1–Q3 registers, with no other depreciable assets affecting the convention.

Output JSON contains signed adjustments, line tax amounts, control results, findings, source references, reviewer, versions and preliminary tax. Missing/unsupported results are null, not zero. `Trial Balance` in reports is an income/expense ledger summary, not a full double-entry trial balance. `known` adjustment totals are incomplete for held/escalated cases.
