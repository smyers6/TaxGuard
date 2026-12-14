# v3 migration, verification and limitations

## Migration

The existing public TaxGuard and AuditGuard repository pages were inspected; TaxGuard displayed the v2.0 README and structured root. The runtime could not clone GitHub (DNS/network failure). This release is based on the preserved local complete v2 archive, not a verified byte-for-byte copy of current main. Preserve remote changes: clone your existing TaxGuard repository with GitHub Desktop or Git; create a backup branch; compare the extracted release with the clone; copy paths into the same repo; do not delete `.git`; inspect diffs, independently added files, and test before committing/pushing. No original archive paths removed. Do not upload nested README files as root files. Avoid browser upload due to the previously flattened folder structure. The complete archive includes hidden directories. Keep the repository URL.

Baseline: 81/81 automated tests (69 original + 12 v2), 150/150 corporate expected matches, all rerun. Expanded build: 127/127 tests (46 new), 20/20 authored new engagement expectations, 140/140 structural checks, 20 new workbooks reopened with no external links. Local HTTP endpoint integration test exercises demo, actual calculation, ZIP download and request token rejection; no visual interactive browser test. AuditGuard engine actually executed against an adapted 2025 synthetic input; adapter verified the output and expected tax results. See actual logs in examples. No remote writes or genuine Agent runs. Original MIT LICENSE unchanged. No professional tax reviewer evaluated this release.

## Not achieved

The master spec remains partially fulfilled. Targets of 1,000 scenarios, 200 patterns, 300 tests, 50 engagements, 50 Agent cases and 30 supported complete draft returns were not reached. Twelve new partial drafts, including ten with selected table lines, are not full return preparation. IRS PDF binary download failed; no populated official PDF forms. Only 35 transcribed IRS table bands, not comprehensive tables. No 2026 support, new credits, detailed depreciation elections, capital gain tax, rental loss limitations, full QBI, completed partnership/S corp forms or basis schedules. No arbitrary PDF/OCR, full account mapping, automated legal research, jurisdiction-specific calculation, deadline tracking, persistent dashboard, reviewer-note state machine, formal schema for every entity or multi-user deployment. A small versioned synthetic engagement schema is provided as documentation of the restricted individual workflow. Source versions are preserved in the input/register, not a persistent document store. Independent arithmetic checks are not independent legal opinions. All output remains pending human review.

## Next steps

1. Verify full IRS table data and actual form field mappings; implement narrowly supported official PDF draft generation with independent rendered/field validation.
2. Expand deductions/credits and SE/QBI, then basis/depreciation and return-level partnership/corporate mapping using verified year-specific authority.
3. Improve extraction for authentic-style layouts and explicit human confirmation, correction histories, and account mapping.
4. Add persistent local review state with secure deletion and more robust validation. Perform dependency security review and authenticated Agent evaluation; then independent professional review.
