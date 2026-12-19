# LukkoTumbo Detector

## Annotator 1.5.3 · Windows x64 · Ctrl+S v2

**[ZIP'i indir](https://raw.githubusercontent.com/furkanisanci/lukkotumbo-detector/refs/heads/handoff/annotator-153-pretraining/releases/annotator/Annotator-1.5.3-KayitDuzeltmesi.zip)** · [Kurulum ve kullanım](docs/ANNOTATOR_1_5_3.md) · [Eğitim öncesi teslim](docs/EGITIM_ONCESI.md)

ZIP'i yeni bir klasöre çıkarıp `app/LukkoTumboAnnotator.exe` dosyasını
aç. Önce mevcut çalışma alanını yedekle. Eski sürümün üzerine yazma.
Elle etiketleme için alt modülü derlemek gerekmez.

**CMSE 473 final demo, 18–21 December 2026.** See the
[milestones and handoff](docs/FINAL_DEMO_PLAN.md). The portable editor
is a separate build from the v1.5.1 source pin. Training data and the
ASUS transfer package remain private. Sections below cover the research baseline.

The YOLO26n-seg pipeline uses `0:pothole` and `1:speed_bump`. The reviewed
Veri_v7 release has 2,227 training, 478 validation and 476 held-out test
images. This branch covers preparation through validation of the handoff.
Training runs and model quality measurements are tracked separately.

## Collaboration Workflow

The project has two repositories. Keep all working data out of both.

- Main: https://github.com/furkanisanci/lukkotumbo-detector
- Annotator: https://github.com/furkanisanci/lukkotumbo-annotator (pinned submodule at tools/annotator-desktop)

```powershell
git clone --recurse-submodules https://github.com/furkanisanci/lukkotumbo-detector.git
cd lukkotumbo-detector
git submodule update --init --recursive
# No LFS objects are used. If LFS is installed, git lfs pull is a no-op.
.\.isolation\portable\create_environment.ps1
.\.venv\Scripts\python.exe -B .isolation/portable/check_lock.py
.\scripts\verify_models.ps1
.\tools\annotator-desktop\run.ps1 -BuildOnly
.\tools\annotator-desktop\run.ps1 -Tests
.\tools\annotator-desktop\run.ps1 -UiTests
.\tools\annotator-desktop\run.ps1 -Demo
```

Use the portable installer only for a new environment; it refuses an existing .venv. It uses local Python 3.11, caches/temp and pinned packages (PyTorch 2.7.1 CUDA 12.6, Ultralytics 8.4.158). Install compatible drivers/.NET 10 separately; setup does not modify them. Initial package installation needs network access; inference and annotation operate offline. The current environment is preserved, not reinstalled.

Datasets are **not on GitHub**. Obtain the three exact ZIPs separately from the project owner, then follow [DATASET_SETUP.md](docs/DATASET_SETUP.md). Raw/staging/processed directories, image/video files, large galleries, caches and machine-specific originals remain local and are never staged. Source URLs/licenses/checksums are in configs/dataset_sources.json. No dataset is downloaded by clone or setup.

Two approved base model files are normal Git blobs, all below 100 MiB, with checksums in configs/model_assets.json. **LFS storage/transfer usage: zero; no paid LFS is authorized.** The two base models are yolo26n-seg.pt and mobile_sam.pt; four historical COCO8 smoke checkpoints remain LOCAL ONLY because their pickle metadata contains machine-specific paths. Owner distribution authority was confirmed; upstream/Enterprise terms remain applicable. Optional verify_models.ps1 -DownloadMissing retrieves only the two canonical release assets with SHA256 verification; local-only smoke checkpoints are not downloaded or uploaded.

See [COLLABORATION_GUIDE.md](docs/COLLABORATION_GUIDE.md) for feature branches, PRs, conflicts, submodule SHA updates and access. No collaborator invitation has been sent because the second username has not been supplied.

## Dataset and annotation workflow

Farzad v1 has 780 polygon-annotated images; SB_CW_USBv1 **v3** has 8,628 detection images; Speed Bumps Detection v7 has 2,062. Exports declare CC BY 4.0; retain source/author/version/license and transformations when transferring data. Marked/unmarked bumps both map to class 1, with subtype retained in metadata. Five-field detection boxes are prompts, not segmentation polygons.

The small portable JSON snapshots in review-history/ preserve 20 Farzad human decisions and two user draft revisions at migration time; they contain no images or large dataset manifest. Originals stay untouched locally. Restore requires the exact source identities and matching original annotations; the restore script defaults to dry-run and refuses conflicts. Read [DATASET_VERSIONING.md](docs/DATASET_VERSIONING.md).

The earlier Farzad snapshot recorded 19 reviewed, 1 rejected and 760 pending
images at migration time. See the [December release](docs/EGITIM_ONCESI.md)
for the decisions used in the combined dataset.

The C#/.NET 10/Avalonia source submodule stays pinned to v1.5.1.
Use the [portable 1.5.3 save fix](docs/ANNOTATOR_1_5_3.md) for the
December workflow. Preserve JSON revisions and verify source classes
before saving. See [team handback](docs/TEAM_ANNOTATION_GUIDE.md)
and [historical project handoff](docs/CODEX_PROJECT_HANDOFF.md).

With the locally prepared M2-1C V1.2 handoff:

```powershell
.\tools\annotator-desktop\run.ps1 -Manifest datasets/staging/sam-m21c-review-v12-20261020/desktop-manifest.json
```

Original SAM evidence is unchanged: 3 geometry-valid proposals and 7 correction cases await semantic human review. Cases 06/07 retain a possible shared-scene warning. Native V1.2 acceptance is NOT VERIFIED until the user tests save/restart/manual annotation.

## Tests and development status

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp .runtime/tests-UNUSED-NAME
.\tools\annotator-desktop\run.ps1 -Tests -Integration
.\tools\annotator-desktop\run.ps1 -UiTests -Integration
.\tools\annotator-desktop\run.ps1 -V12Tests
.\tools\annotator-desktop\run.ps1 -SamBridgeTest
```

Python tests use synthetic fixtures, not datasets. Pure Core tests have 47 checks; integrated mode adds two (49). Existing V1.1 UI has 28 routed-event checks; V1.2 fixtures add 30. Real pilot checks use -SamPilotTests and its local -Manifest. SAM bridge needs local data, weights and main .venv. Programmatic checks are not native OS input automation. Previous 6/6 manual V1.1 acceptance is separate from the pending V1.2 user acceptance.

Portable milestone notes and sanitized historical reports are under docs/development-history/. Private original reports, isolation inventories and backups remain on disk. Source checks and staged payload scans run before commit; dataset prefixes/media are denied and approved weights must match exact checksums.

## Scope and roadmap

Camera -> YOLO26n-seg -> future temporal processing -> future risk evaluation -> future warning. Current inference/benchmark tools are available; generic COCO weights are not a trained pothole/speed-bump detector. Next work is explicitly authorized M2 mask review/correction and leakage-safe data preparation, followed by separately authorized training/evaluation. Geometry validity and test success are not road accuracy or operational-safety measurements. Do not use this prototype for driving decisions.

No general public repository code license is granted here; third-party terms and the owner's confirmed private collaboration permissions remain separate. See NOTICE.md and THIRD_PARTY_NOTICES.md.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
