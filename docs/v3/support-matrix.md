# Support matrix — v3.0.0

Only calendar 2025 US federal. No official fillable IRS PDF population; the official PDF download failed in the build runtime. PDF *input* means a marked one-page synthetic text template. Outputs are JSON, CSV, draft text and XLSX. All returns are partial educational form-line worksheets.

| Workflow | Support level |
|---|---|
| Form 1040 wages/ordinary interest/dividends | Existing partial fields plus selected verified table rows, withholding, estimated payments and illustrative refund/due fields under explicit no-other-tax/credit and simple standard-deduction scope |
| IRS tax table | 35 transcribed bands; other bands and taxable income >=100,000 withhold line 16. V2 separate bracket estimate retained. |
| Form 1120 and Schedule J | Existing partial lines and original corporate engine retained |
| Schedule C / SE | Existing provisional single-owner calculations, QBI and additional taxes remain blockers |
| Schedule D / Form 8949 | New capital gain and holding-period supporting schedule only; no net capital gain tax, loss limitation, return mapping, or wash-sale engine |
| Schedule E | New rental income/expense supporting schedule before passive/at-risk limitations; no return mapping |
| Forms 1065, 1120-S / K-1 | New verified fixed-share allocations of selected nonnegative items; no K-1 population, tax-basis capital, ownership changes or owner-level limitations |
| Form 4562 / M-1 | Existing restricted corporate supporting calculations and book-to-tax reconciliation; no additional depreciation elections |
| Schedule A | Simple user-supplied deduction comparison, no itemized deduction eligibility engine |
| Schedules 1, 1-A, 2, 3, B; 8995/8995-A; 8812; 8863 | Screening/research only; no supported credit amounts or full QBI |
| L, M-2; 1125-A/E; 4797; 4868; 7004; 1040-ES | No new preparation, research required |
| 2026 / state / international returns | Unsupported; no automatic deadline or election calculations |
| Review | Source-sum checks, tax-table tie, reconciliation, duplicate/correction controls, open review notes; no professional approval |
| Prior-year rollforward | Proposed opening amount from verified 2024 closing record; no automatic carryforward eligibility |
| Local app | Synthetic demo selection, JSON editing, five-format file upload, engine results, provenance, review issues and ZIP download. No persistent dashboard, multi-user access, review-note state management or authentication. |
| Integration | Actual AuditGuard v2 JSON report; all proposals explicitly confirmed, reconciled, mapped under separate tax attestations; partial acceptance and unsupported account treatment blocked |

See `docs/preparation-guide.md` and `docs/tax-rules.md` for legacy limitations. No arbitrary ERP parsing or full tax filing.
