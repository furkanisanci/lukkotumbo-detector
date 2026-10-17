# LukkoTumbo Detector

Private two-class YOLO26n-seg research pipeline: `0:pothole`, `1:speed_bump`. Dataset import, polygon validation, human review, MobileSAM proposals, image/video inference and benchmarking are implemented. A real road model has not been trained; M2-1C geometry improvements and M3 training are not complete and are not started by setup.

## Collaboration Workflow

Both repositories require private access:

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

Farzad human state: 19 reviewed, 1 rejected, 760 pending. Technical gates remain separate: pic-149 rejected/family hold, pic-288 reviewed + needs_correction, pic-142/pic-88 split quarantine. No record is automatically approved for training. Final two-class training data is incomplete. Do not interpret augmentation families or geometric validity as independent samples or semantic correctness.

The C#/.NET 10/Avalonia V1.1 editor supports polygon/vertex editing, zoom/pan, focus-aware arrows, Ctrl+S, undo/redo and immutable atomic revisions. Save Draft is not approval. Source code has a single authority in the annotator repo; main tracks its SHA. Main Python owns SAM inference via the documented job-file CLI contract. No remote sync service or old four-class ONNX runtime is used.

## Tests and development status

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp .runtime/tests-UNUSED-NAME
.\tools\annotator-desktop\run.ps1 -Tests -Integration
.\tools\annotator-desktop\run.ps1 -UiTests -Integration
.\tools\annotator-desktop\run.ps1 -SamBridgeTest
```

Python tests use synthetic fixtures, not datasets. Pure Core tests run without data (23); real-data mode adds two checks (25). UI has 28 routed-event checks in synthetic and local-data modes. SAM bridge requires local data, weights and main .venv. Programmatic UI checks are not native keyboard/mouse automation. The user reported 6/6 manual V1.1 acceptance checks; this migration reports automated checks separately.

Portable milestone notes and sanitized historical reports are under docs/development-history/. Private original reports, isolation inventories and backups remain on disk. Source checks and staged payload scans run before commit; dataset prefixes/media are denied and approved weights must match exact checksums.

## Scope and roadmap

Camera -> YOLO26n-seg -> future temporal processing -> future risk evaluation -> future warning. Current inference/benchmark tools are available; generic COCO weights are not a trained pothole/speed-bump detector. Next work is explicitly authorized M2 mask review/correction and leakage-safe data preparation, followed by separately authorized training/evaluation. Geometry validity and test success are not road accuracy or operational-safety measurements. Do not use this prototype for driving decisions.

No general public repository code license is granted here; third-party terms and the owner's confirmed private collaboration permissions remain separate. See NOTICE.md and THIRD_PARTY_NOTICES.md.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
