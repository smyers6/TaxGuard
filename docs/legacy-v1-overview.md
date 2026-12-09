# TaxGuard AI

**Synthetic corporate tax reconciliation · Python validation · reusable Agent Skill**

Corporate tax teams reconcile financial accounting income to taxable income, document differences, and resolve incomplete or unsupported tax positions before finalizing a return. TaxGuard AI demonstrates this review workflow for fictional calendar-year 2025 domestic C corporations. It combines deterministic Decimal calculations with an Agent Skill that explains results and identifies matters for a human reviewer. It is an educational portfolio prototype, not tax preparation software or professional tax advice.

## What it does

- Reconciles after-tax book income to supported preliminary taxable income.
- Classifies verified permanent and temporary differences, including qualifying meals, nondeductible entertainment and governmental fines, federal income tax expense, exempt interest, and a narrow deferred-accrual case.
- Calculates limited first-year GDS MACRS for verified 5- and 7-year property with a documented bonus depreciation election out and no section 179 deduction.
- Computes regular corporate tax at 21% and the difference from documented estimated payments, only for supported and fully reconciled cases.
- Flags missing documentation, duplicate line IDs, date and currency issues, asset inconsistencies, unsupported elections and complex tax positions. Negative income and NOL issues are escalated rather than automatically calculated.
- Produces nine-sheet Excel workpapers, structured JSON, CSV reports, and a management summary. All cases require human approval.

## Verified local software results

| Metric | Observed result |
|---|---:|
| Synthetic records / distinct patterns | 150 / 50 |
| Expected classification matches | 150 / 150 |
| Supported calculations (all four expected amounts) | 69 / 69 |
| Expected exception-code recall | 102 / 102 |
| Clean-case false positives | 0 / 69 |
| Missed expected escalations | 0 / 60 |
| Supported reconciliation ties | 69 / 69 |
| Automated test methods | 69 / 69 passed |
| Codex evaluation cases | 15 defined; 0 executed |

Three distinct IDs repeat each of 50 independently hand-specified patterns; these are not 150 independent legal scenarios. Expected outcomes are developer-authored, not CPA-validated. Classification and numerical agreement are measured separately; these results are not real-world tax accuracy or evidence of Agent performance. See [metrics](../examples/software_metrics.json), [test record](../examples/test_results.txt), and [evaluation plan](../evals/agent_cases.md).

## Workflow

```mermaid
flowchart TD
    A[Synthetic JSON / CSV / XLSX] --> B[Strict input parser]
    B --> C[2025 policy + Decimal engine]
    C --> D{Unresolved findings?}
    D -->|No| E[Preliminary tax workpaper]
    D -->|Yes| F[Hold or escalate; withhold tax]
    E --> G[JSON / Excel / CSV / Markdown]
    F --> G
    G --> H[Agent Skill interprets results]
    H --> I[Qualified corporate tax reviewer]
```

## Example: mixed fictional company

| Component | USD |
|---|---:|
| After-tax book income | 79,000.00 |
| Meals disallowance | +100.00 |
| Nondeductible fine | +300.00 |
| Exempt interest | -500.00 |
| Book versus supported tax depreciation | -1,000.00 |
| Preliminary taxable income | 77,900.00 |
| Regular tax at 21% | 16,359.00 |
| Documented estimated payments | 10,000.00 |
| Preliminary regular-tax balance | 6,359.00 |

Status: READY FOR HUMAN REVIEW, not approval. See the [five-company workpaper](../examples/companies/tax_workpapers.xlsx) and [150-case workpaper](../examples/demo/tax_workpapers.xlsx).

## Quick start (Windows)

Download or clone the entire repository, extract if needed, and open PowerShell in the folder containing this README. Python 3.11+ is required. The core engine requires no API key, AI subscription or external accounting system. Installing dependencies requires ordinary package access.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m evals.software_eval
.\.venv\Scripts\python.exe -m taxguard data/synthetic.json --out output/demo
.\.venv\Scripts\python.exe -m taxguard data/companies.json --out output/companies
```

On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows Python executable. Each output directory must be new or empty. Do not delete prior results to rerun; use a new directory. To regenerate fixtures, run `python -m evals.make_fixtures` from the root (overwrites generated fixture files only). The core commands were tested locally on Linux; Windows instructions and hosted CI have not been exercised.

### Input formats

Use `data/synthetic.json`, `.csv`, or `.xlsx` with the same CLI; choose a different output folder for each run. The CSV and XLSX formats carry nested JSON records in a single `record_json` text column, not arbitrary financial spreadsheets. See the [input contract](data-dictionary.md) for all fields and template examples. The five separate company datasets contain simplified income/expense statements, summarized end-of-year balances, assets where applicable, and supporting attestations; they are not complete GAAP statements or double-entry trial balances.

### Generated output

- `review.json`: deterministic amounts, source references, control results, findings, status, reviewer and versions.
- `tax_workpapers.xlsx`: Executive Summary, Trial Balance (income/expense ledger summary), Book-to-Tax Reconciliation, Deduction Analysis, Fixed Assets, Federal Tax Calculation, Exception Register, Tax Rule References, Review Checklist.
- Three CSV extracts and `management_summary.md`.

The workbook uses Python-calculated values and cached reconciliation/tax check formulas. Held or escalated tax results are blank, not zero. No portfolio-wide liability total is computed across unrelated synthetic companies.

## Use as a Codex Skill

Open the entire repository in a local Codex client. The project-scoped Skill is `.agents/skills/taxguard/SKILL.md`; the Python package and data must remain alongside it. OpenAI documents project-scoped skills in `.agents/skills/` ([official installation reference](https://developers.openai.com/api/reference/cli)). Install dependencies first and invoke the Skill from the root, for example:

> Use $taxguard to review data/fictional_companies/mixed.json using the installed virtual-environment Python. Write reports to output/agent-mixed. Explain the permanent and temporary differences and the required human review without changing the deterministic findings.

Confirm visible Skill discovery and actual command execution before claiming Agent evaluation. See [Agent evaluation cases](../evals/agent_cases.md). The Skill is a reusable instruction file, not a hosted AI service or GitHub-native plugin.

## Sources and scope

- [2025 IRS Form 1120 instructions](https://www.irs.gov/instructions/i1120): regular corporate rate and reconciliation guidance.
- [2025 IRS Publication 463](https://www.irs.gov/publications/p463): qualifying meals and entertainment treatment.
- [2025 IRS Publication 946](https://www.irs.gov/publications/p946): restricted depreciation method and table A-1.
- [2025 IRS Publication 334](https://www.irs.gov/publications/p334): general economic performance principle.
- [Schedule M-3 instructions](https://www.irs.gov/instructions/i1120sm3): scope threshold.

Read the [rule register](tax-rules.md) and [limitations](limitations.md) before interpreting results. Human attestations are required for actual eligibility; the engine does not establish tax treatment independently. It does not compute §179, bonus depreciation, interest or charity limitations, NOL utilization, credits, CAMT or other taxes. No tax returns, state or international rules, actual records, payments or elections. Tax rates and safeguards are locked for this version; hypothetical changes must not be treated as law.

## Security and development

See [security](../SECURITY.md), [architecture](architecture.md), [dependencies](dependencies.md), and [contributing](../CONTRIBUTING.md). Input data is untrusted; no embedded instructions are executed. The Python workflow is offline, and spreadsheet formulas from inputs are rejected. Report text is inert. A human must review any result. The original AuditGuard project remains separate and unchanged.

Next steps: genuine Codex evaluation, hosted CI verification, independent tax-professional review, richer source ledgers, multi-year depreciation and NOL evidence review. New tax treatments require authoritative research and regression tests.

## License

Released under the [MIT License](../LICENSE), with project-level attribution to TaxGuard AI contributors. Commercial reuse is permitted subject to the license terms. This educational prototype is not validated for production tax preparation, confidential taxpayer data or filing. No professional tax advice or warranty is provided. Nothing has been published by this build.
