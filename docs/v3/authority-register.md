# 2025 authority register — selected rules

Research performed December 2026. This is limited implementation research, not a comprehensive legal review. The existing corporate rule register in `docs/tax_rule_register.json` remains unchanged.

| Rule ID | Year and scope | Authority | Implementation and exclusions |
|---|---|---|---|
| IND2025 | 2025 federal individual, confirmed ordinary-income case | [2025 Form 1040 instructions](https://www.irs.gov/instructions/i1040gi), [2025 standard deduction changes](https://www.irs.gov/irb/2025-45_IRB) | Basic standard deduction and source-sum AGI; no age/blindness/dependent adjustments, spouse itemization, credits, Schedule 1-A or complex elections. |
| IND2025-TABLE | 2025 line 16, supported ordinary-income situation | [2025 Form 1040 instructions, Tax Table](https://www.irs.gov/instructions/i1040gi) | Exact transcribed subset only, lower inclusive/upper exclusive. For example, 44,250–44,300 single 5,075 and 25,300–25,350 joint 2,562. No lookup outside subset. No extrapolation, no claim full official table. |
| IND2025-PAYMENTS | 2025 selected Form 1040 lines | [2025 Form 1040 instructions](https://www.irs.gov/instructions/i1040gi) | Supported 25a, 25b, 25d, 26, 33 and simple 34/37 relationships; no refundable credits, estimated penalty or refund allocation election. |
| CAP-SUPPORT | 2025 simple capital transaction | [IRS Publication 544](https://www.irs.gov/publications/p544), [Topic 409](https://www.irs.gov/taxtopics/tc409) | Confirmed basis/proceeds and over-one-year holding period only; no wash sales, gifted/inherited basis, gains tax or loss deduction. |
| RENT-SUPPORT | 2025 full-year fair-market rental, no personal use | [Publication 527](https://www.irs.gov/publications/p527) | Supplied verified expense/depreciation amounts; no passive loss or at-risk limitation. |
| PART-SUPPORT | 2025 partnership | [Instructions for Form 1065](https://www.irs.gov/instructions/i1065), [Partner K-1 instructions](https://www.irs.gov/instructions/i1065sk1) | Verified agreement-specific fixed share of nonnegative items; no basis, special allocations or liabilities. |
| S-SUPPORT | 2025 S corporation | [Instructions for Form 1120-S](https://www.irs.gov/instructions/i1120s) | Unchanged pro rata daily ownership shares only; no changes or shareholder tax calculations. |
| SECURITY | Synthetic-only design | [IRS safeguarding taxpayer data resources](https://www.irs.gov/forms-instructions-and-publications?find=4557) | Local-only prototype. Publication 4557 is a reference, not evidence of compliance. |

Sources are IRS instructions and guidance; they do not displace statute, regulation or professional review. No 2026 rules or draft forms were implemented. External authority URLs were checked using public web access; the official form binary could not be downloaded in the runtime. No legal citations were invented. Verify sources and current applicability before extending the engine.
