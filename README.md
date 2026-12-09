# TaxGuard AI v2.0.0

Open-source educational tax preparation and compliance Agent Skill with deterministic Python calculations, structured client intake, partial draft return worksheets and Excel workpapers.

## What it does

- Organizes structured synthetic client documents, maps source fields and flags missing or corrected statements.
- Calculates limited 2025 individual ordinary-income bracket estimates and provisional Schedule C/SE amounts.
- Preserves the original 2025 domestic C corporation book-to-tax engine, deduction screening and limited MACRS calculations.
- Generates partial Form 1040 and Form 1120 line worksheets, prior-year comparisons, draft client questions and reviewer handoff packages.
- Produces nine-sheet engagement workbooks; the original corporate workbooks remain available.

**DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING.** No full official returns, electronic filing, approval or live taxpayer data. Individual estimates are not IRS tax-table calculations. Partnership, S corporation, state, credits and other complex issues are escalated, not calculated. Arbitrary PDF/OCR extraction is not implemented.

## Quick start

From the extracted repository root, with Python 3.11+:

```sh
python -m pip install -r requirements.txt
python -m taxguard.preparation data/engagements/FIC-ENG-01.json --out output/engagement-01
python -m taxguard data/synthetic.json --out output/corporate-demo
python -m unittest discover -v
python -m evals.software_eval
```

The engagement output directory must be new. Review engagement.json, workpapers.xlsx and client-questions.txt. The original corporate command is unchanged. In Codex, open the repository root and invoke `$taxguard`; actual agent execution remains untested.

## Verified local tests

81 automated test methods passed (69 original, 12 new). Original 150 synthetic records across 50 patterns matched their expected results. Twenty new engagement fixtures passed the documented expectation checks and generated workbooks. Six engagements produced partial return lines; fourteen required review. The new fixtures include repeated case families and escalation examples; they do not validate comprehensive tax preparation. No authenticated AI agent evaluation or hosted CI execution was performed.

## Documentation

- [Preparation workflow and IRS references](docs/preparation-guide.md)
- [Form support matrix](docs/form-support.md)
- [Original corporate workflow](docs/legacy-v1-overview.md)
- [Local test results](examples/v2-test-results.txt)
- [Original evaluation results](examples/v2-regression-metrics.json)

All public examples are synthetic. Do not enter real tax records, identifiers or credentials. No filing, payments, signatures, client messages or elections are authorized. Professional review is mandatory. MIT license; see LICENSE.
