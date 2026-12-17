# Privacy and synthetic-data boundary

This repository is an educational simulation. Do not provide real taxpayer/client records, identifiers, credentials or confidential business files. Synthetic labels are not a guarantee of anonymization. Check all examples before committing. No external API, analytics, electronic filing or transmission is implemented. The localhost demo does not persist engagement data; exported files are written to a temporary directory, compressed and removed, though OS/runtime caches may remain. Downloaded packages and manually created CLI output directories remain on your device until you delete them. `.gitignore` excludes private and output directories. Do not expose the server publicly. Host agents may have separate data processing policies. The software is not a professional security program or legal compliance certification. See IRS Publication 4557 and the Security policy for further guidance.

## Browser lab

Only fictional case IDs, edits, acknowledgments and notes belong here. Never type personal information. Local storage belongs to a browser profile and origin. Tabs in the same profile can share local data. Reset discards the current case. Clear site data for all cases. Local file persistence depends on the browser. Downloads persist separately.

The static build self-hosts the worker, Pyodide, wheels and fonts. The worker dispatches the bundled manifest and allowlisted synthetic cases. No arbitrary filenames or uploads are accepted. Use text nodes for notes and keep them out of spreadsheets. The workbook generator disables automatic formula and URL interpretation. Only explicit clicks open external references. The hosting provider could log normal asset requests. No production security assessment has been performed.

## Company workspace exception to the earlier case-only policy

The new Sources view reads selected synthetic spreadsheets, CSV and text PDF statements on-device. The individual case library still uses packaged sources. Files are parsed inside the Python worker. Never open hostile files or real tax records. Browser storage is plaintext and shared by the current origin and profile. Saved records contain extracted values, notes, references and selected scenarios. Saved projects persist until deletion or clearing site data. Deleting a record cannot recall PDF, spreadsheet or browser backups. Unsaved analysis inputs disappear on reload. Only export after applying edits. No filing, messaging, remote analytics or model access.
