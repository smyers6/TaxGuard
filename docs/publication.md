# GitHub upload instructions
Extract the repository ZIP. Open the folder containing README.md, including `.agents` and `.github`.
Review the synthetic data, test logs, limitations and included [MIT license](../LICENSE). Confirm your rights to distribute the material and the project-level copyright attribution before publishing.

Use a Git checkout of the [existing TaxGuard repository](https://github.com/smyers6/TaxGuard) and create a branch from its current default branch. If applying a ZIP release, extract the release ZIP into a separate directory and review the differences before copying files to your checkout. Keep the relative paths and include dot-directories. Review independently edited files and obsolete paths before staging changes.

Verify the root `README.md` and `LICENSE`, `.github/workflows/tests.yml`, and `.agents/skills/taxguard/SKILL.md`. Inspect the staged diff and run the local tests before committing. Push the reviewed branch and open a pull request. Check the Actions tab for the actual hosted run.

Optional repository topics: accounting, corporate-tax, book-to-tax, python, agent-skills, excel, tax-compliance.
