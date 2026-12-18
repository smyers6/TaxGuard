[Educational release candidate — build, rules, checks and limits](docs/education-release.md)

Use fictional data only. Build dist before serving. The release notes supersede earlier browser storage and intake instructions.

# TaxGuard AI v3.0.0

## Analysis workspace

[Walkthrough and scope](docs/analysis.md) · [Sample ledger](examples/analysis/Northline-Ledger.xlsx) · [Report](examples/analysis/Northline-Analysis.pdf) · [Excel](examples/analysis/Northline-Analysis.xlsx)

Open **Explore live demo** for Northline Supply or **Start tax analysis** for a new fictional company. Build with `npm install --ignore-scripts`, `python build_demo.py` and `python standalone.py` from this branch. Open TaxGuard-Demo.html in Chromium. The static site is generated under dist. Opening the source index directly skips the build step and will fail.

## Interactive browser lab

[Demo walkthrough](PRODUCT.md) · [Build and tests](docs/browser-release.md) · [Design file](https://www.figma.com/design/jm67FS78nW1zwwnQYT9pjS) · [Design review](DESIGN.md)

Browse 27 fictional files, trace a draft line, compare a correction and export workpapers. Build the static site before opening it. No public deployment is verified.

![TaxGuard case file](docs/screens/desktop.png)

**Open-source educational tax preparation and accounting automation.** TaxGuard combines a reusable Agent Skill with deterministic Python calculation, synthetic document extraction, partial return-line preparation, Excel workpapers, independent reconciliation checks and a local browser interface.

## What changed in v3

- Reads explicitly marked synthetic W-2, 1099 and supporting templates in PDF text, TXT, JSON, CSV and XLSX. Detects exact duplicates, conflicting IDs, missing documents and unconfirmed corrections; tracks source fields and document hashes.
- Extends the existing 2025 individual workflow with **35 source-checked tax-table bands** and partial Form 1040 payment/refund/balance-due lines for confirmed simple cases. Unverified table bands remain blank. V2 bracket estimates are explicitly separate.
- Preserves the original domestic C corporation reconciliation, supported deduction and restricted depreciation engine. Adds independent arithmetic checks, simple capital gains, rental and fixed allocation supporting schedules, proposed rollforward and deduction comparisons.
- Imports the actual AuditGuard v2 financial report format only after explicit acceptance of all proposed adjustments and independently confirmed tax mappings; reconciles the trial balance before running the legacy tax engine.
- Generates Excel engagement workpapers, a structured review report, CSV return lines, draft client questions and reviewer handoff. A local browser demo uses actual engine results and can export ZIP packages.

**DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING.** Use synthetic data only. No full returns, official PDF population, arbitrary IRS form extraction, OCR, electronic filing, professional approval, state/2026 calculations or autonomous communication. See the [support matrix](docs/v3/support-matrix.md).

## Quick start

Clone the current default branch into a fresh folder (or update an existing Git checkout). Run commands from the repository root containing `taxguard`, `data`, and `.agents`. Python 3.11+ is recommended.

```sh
git clone https://github.com/smyers6/TaxGuard.git
cd TaxGuard
python -m venv .venv
# Activate the environment first (macOS/Linux: source .venv/bin/activate; Windows PowerShell: .\.venv\Scripts\Activate.ps1).
python -m pip install -r requirements.txt
python -m taxguard.v3 data/v3/engagements/FIC-V3-01.json --out output/v3-demo
python -m taxguard.local_app
```

Use the virtual environment interpreter (`.venv/bin/python` on macOS/Linux or `.venv\Scripts\python.exe` on Windows) for installation and commands if the environment is not activated. Open **http://127.0.0.1:8765** for the synthetic demo. Do not expose the app publicly. Stop with Ctrl+C. Output directories must be new.

Existing commands still work:

```sh
python -m taxguard data/synthetic.json --out output/corporate-demo
python -m taxguard.preparation data/engagements/FIC-ENG-01.json --out output/v2-demo
python -m taxguard.integration_demo
python -m unittest discover -v
python -m evals.software_eval
python -m evals.v3_eval
```

## Example: document to return

A fictional single filer with 60,000 wages, 6,000 withholding, confirmed basic standard deduction and no other tax issues has taxable income of 44,250. The published 2025 table row for that band gives 5,075 regular tax and an illustrative 925 overpayment. The actual output links these amounts to input fields, calculation dependencies and review checks. This is a partial draft, not an approved return.

See [example engagement](examples/v3/FIC-V3-01/engagement.json) and [example workbook](examples/v3/FIC-V3-01/workpapers.xlsx). To test PDF extraction, put just `data/v3/documents/synthetic-w2.pdf` into a separate folder and use `--documents <folder>` with the same engagement. This is a synthetic template, not an official W-2.

## Verified local results

| Metric | Result |
|---|---:|
| Original v1/v2 regression tests | 81/81 |
| New v3 automated tests | 46/46 |
| Combined automated tests | 127/127 |
| Original corporate synthetic cases | 150/150 expected matches |
| New engagement expectations | 20/20 |
| New partial draft engagements | 12 (10 with verified table line 16) |
| New engagements blocked for review | 8 |
| New generated workbooks reopened | 20/20 |
| New structural checks | 140/140 |
| Local HTTP test | Passed |
| Authenticated Agent evaluations / official IRS PDFs | 0 / 0 |

These are synthetic, restricted-scope checks, not a real-world accuracy estimate, comprehensive legal validation or assurance. The 20 new scenarios and original 20 engagement examples are separate fixture collections; not 40 wholly unique tax patterns. No measured human productivity savings. No hosted CI run was observed.

## Agent Skill

The local Skill remains at `.agents/skills/taxguard/SKILL.md`. Open the whole repository in a compatible agent environment and invoke `$taxguard` if supported. Verify actual command execution and generated artifacts. The Skill is not a standalone tax engine. Prepared Agent cases are not executed.

## Documentation

- [v3 workflow and source templates](docs/v3/workflow.md)
- [v3 form and feature support matrix](docs/v3/support-matrix.md)
- [v3 authority register](docs/v3/authority-register.md)
- [AuditGuard integration](docs/v3/integration.md)
- [Local test log](examples/v3-test-results.txt)
- [New engagement results](examples/v3-evaluation.json)
- [Corporate regression results](examples/v3-legacy-regression.json)
- [Original v2 workflow](docs/preparation-guide.md)
- [Original corporate workflow](docs/legacy-v1-overview.md)
- [Pending Agent evaluations](evals/v3-agent-cases.md)
- [Migration and remaining limitations](docs/v3/release.md)
- [Privacy](PRIVACY.md) and [security](SECURITY.md)

MIT license. Original license preserved. All public data is synthetic. A qualified reviewer must validate tax positions and all omitted fields. Never file, sign, pay, send messages or enter real taxpayer data with this software.
