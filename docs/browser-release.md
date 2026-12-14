# Browser release candidate

The branch starts at figma-web-demo commit 20975f9. The Make project indexed app.js, browser_api.py and engine-worker.js. Make resource body access failed authentication and its browser editor reported unavailable WebGL. The local source came from GitHub. Make was neither synchronized nor published. No external hosting has been activated.

## Build and verify

Run in a clean checkout using Python 3.11+ and Node with npm. Install dependencies into a virtual environment.

```sh
python -m pip install -r requirements-web-test.txt playwright
npm install --ignore-scripts
python build_demo.py
python standalone.py
python -m unittest discover
python -m unittest discover -s web_tests
python -m evals.v3_eval
python -m http.server 8040 --bind 127.0.0.1
```

Open http://127.0.0.1:8040/dist/ or download TaxGuard-Demo.html and open in Chromium. In another shell set CHROME to the Chromium executable and run `python web_tests/check_ui.py`. Set OFFLINE=1 to exercise the standalone file without networking. The script regenerates screenshots under docs/screens. The original local server and archived website/server.py are separate applications. Never expose a development server publicly.

## Results

127 original tests passed on main and figma-web-demo. The saved FastAPI package passed 141 before integration. On the feature branch 127 core, 14 restored FastAPI and 6 browser API tests passed. All 20 v3 fixtures matched expectations. No independent tax-law certification.

Chromium 138 via Playwright exercised keyboard entry, all 27 options, corrected and invalid wages, source templates, scenario comparison, review notes, missing W-2 acknowledgment, reset, browser isolation, refresh, trial balance confirmation, adjustment detail and XLSX/ZIP downloads. Checked a corrected 60010 in the downloaded workbook, 12 sheets, no external links, valid ZIP and embedded workbook. Tested widths of 1440, 1360, 768, 390 and 320 px. No physical phones, Safari, Firefox, production traffic or hosted HTTPS tested.

## Release gates

[Existing Make project](https://www.figma.com/make/WzcoZJMBNbBbCGHUz6rYNp). The static candidate needs a same-origin classic worker, WebAssembly, local fonts and binary ZIP responses. Use only the generated dist contents as site assets. Keep relative paths intact and serve .wasm as application/wasm. If Make cannot carry the asset tree or support these features, stop and seek authorization before alternate hosting. Verify plan and edit permissions. Preview, then repeat calculation, isolation, reload and download checks on the published HTTPS URL from a signed-out browser before announcement.

Review the feature branch diff against main and rerun both suites. Open a pull request after review. Merge only with approval. No changes to main, engine logic, fixture data, MIT terms, skill or local app are required.
