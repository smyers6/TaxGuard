# AuditGuard interoperability — schema 1.0.0

Independent repositories remain independent. The integration reads the JSON financial `review.json` emitted by AuditGuard v2.0.0. The preserved original AuditGuard archive was inspected and its actual `financial.engine.company_review` executed on an adapted 2025 synthetic subscription example. The source is `data/v3/auditguard-source.json` (derived from its 2026 fictional company-03, dates adapted to 2025). `data/v3/auditguard-report.json` is the actual generated report. `data/v3/auditguard-confirmation.json` contains stipulated fictional confirmation of every proposed adjustment, not real sign-off. It separately stipulates revenue tax timing and rent treatment for this exercise. GAAP recognition is not evidence of tax recognition.

From the AuditGuard root:

```sh
python -m financial /path/to/TaxGuard/data/v3/auditguard-source.json --mode company --out output/taxguard-integration
```

From the TaxGuard root, run `python -m taxguard.integration_demo` to independently validate the stored generated report against the confirmed inputs and compare taxable income of 7,000, regular corporate tax of 1,470, and balance due of 470 on estimated payments of 1,000. For a newly generated report, replace the stored path using the `--report` option and supply a separately prepared confirmation with `--confirmation`. The adapter validates the exact report version, calendar-year period, synthetic flag, unresolved count, chart classifications, unadjusted/adjusted trial balance, entry balancing, explicit accepted adjustment IDs, separate tax mappings and evidence. Partial approval is not implemented. No approval, posting, or file mutation occurs. The reported balance is preliminary educational regular tax only. Complex accounts such as COGS and depreciation require a dedicated tax mapping workflow; the existing corporate engine escalates unsupported categories.
