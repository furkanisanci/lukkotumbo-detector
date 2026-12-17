# LukkoTumbo project boundary

For the CMSE 473 final demo, start with the
[current plan and handoff](docs/FINAL_DEMO_PLAN.md) on `develop/final-demo`.
It records the next task, evidence and fallback decisions for this branch.

All commands must use this independent checkout's root as workdir. Resolve the
root from this file; never run Git or project commands in a parent/sibling repo.

Sibling repositories and historical M1 copies outside this checkout are protected. Do not
write, move, delete, build, test, run strategies, change processes, or perform Git
mutations there. Never use that historical M1 as a Python/runtime/data dependency.

Preserve existing files. Use new output names and exclusive creation. Preserve
PROJECT_ISOLATION_PLAN.md and copied historical reports/experiment metadata. Do not
use historical args.yaml/data.resolved.yaml/checkpoint metadata for automatic resume.
Pass explicit local data/model/output paths. Dataset downloads, long training,
deletion and Git mutations require authorization in the current task. Repository
initialization does not authorize training or publishing dataset/model files.

Use the project-local `.venv`, interpreter, cache, temp and Ultralytics settings.
The new environment's sitecustomize.py sets these boundaries before model imports;
do not disable it. No cross-project symlinks/junctions/hardlinks or shared cache.

The original migration records and local backups remain private. Use README.md,
ISOLATED_USAGE.md and .isolation/portable/ for current reusable setup instructions.
Never commit datasets, large local manifests, historical snapshots, absolute user
paths, runtime files or credentials. Small portable review records belong under
review-history/. Model weights require an explicit checksum-reviewed allowlist
and confirmed distribution rights; no paid LFS usage is authorized. Annotator
source has one authority: its private repository, referenced here as a submodule.
Stage an explicit reviewed allowlist.
