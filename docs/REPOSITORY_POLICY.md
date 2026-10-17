# Repository publication policy

This repository contains source code, tests, reusable configuration and portable
documentation. No repository code license has been selected. Dataset, model and
dependency licenses remain separate and must be checked at their sources.

## Included

- All project Python, PowerShell and JavaScript source tools under `scripts/`.
- Foundation, Farzad import and portable runtime-guard tests under `tests/`.
- `configs/`, dependency lists, pytest configuration and project documentation.
- Reusable privacy-safe guard, dependency check and setup tools under
  `.isolation/portable/`.

## Local only

Environments, caches, datasets, real annotation manifests, galleries, model
weights, checkpoints, experiments, logs and historical reports are ignored.
Original migration scripts, file-hash inventories, absolute-path policies and
pre-edit backups remain local under `.isolation/`. Their portable replacements
do not copy any files or runtime dependencies from another project.

The exact source-files allowlist is reviewed before staging. Staged blobs are
checked for large/binary payloads, archive/weight/image files, credentials,
personal machine paths and unexpected filenames. No force push is used.

The detailed initialization report is written to ignored
`reports/GITHUB_INITIALIZATION.md` after publication so it can include the final
commit hash without a self-referential second commit. Its absence from a fresh
clone is intentional. Check the repository history for the published commit.

## Validation scope

Run the full pytest suite with a new project-local temporary directory before a
commit. Run static-gallery checks when the local review artifacts are available.
PowerShell scripts are parsed before publication. Startup-guard policy tests do
not replace an OS sandbox or a second clean-install trial. The initialization
task does not run training, reinstall Python/CUDA, download datasets, approve
masks, or modify any sibling repository.

Initialization validation on 2026-10-17: **52 pytest tests passed** (15 M1, 28
Farzad, 6 portable-guard and 3 repository-audit tests). Five simulated-DOM gallery
behavior checks passed, both setup PowerShell files parsed, and all 45 locked
package versions/dependencies matched. These are engineering checks, not road
accuracy or vehicle-safety measurements.
