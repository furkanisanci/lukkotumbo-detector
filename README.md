# LukkoTumbo Detector

A two-class instance segmentation pipeline for potholes and speed bumps, built around **YOLO26n-seg**. The project currently provides dataset inspection, annotation conversion, human review, validation, and image/video inference tools. A real road model has **not** been trained.

## Project Overview

The intended low-budget system uses a forward-facing vehicle camera to identify road hazards. The current work focuses on reliable data preparation and reproducible model integration. It is a research prototype, not a validated driver assistance product.

## Architecture

```text
Camera → YOLO26n-seg → Temporal Processing → Risk Evaluation → Future Audio Warning
```

Image/video capture, instance segmentation inference, and frame logging are implemented. Temporal processing, risk evaluation, audio warnings, embedded deployment, and real-vehicle validation are planned. Generic pretrained COCO weights do not constitute a trained pothole/speed-bump model.

## Technologies

- Python 3.11, PyTorch 2.7.1 + CUDA 12.6, torchvision 0.22.1.
- Ultralytics 8.4.158 and YOLO26n-seg for instance segmentation.
- OpenCV for images/video; MobileSAM for box-prompt mask proposals.
- NumPy, PyYAML, psutil and pytest. Exact package versions are in `requirements.lock.txt`.
- PowerShell for Windows setup; Node.js is optional for static-gallery behavior checks.

## Installation

Run every command from an independent checkout. Do not place it inside another project's Git repository or share environments/caches with another project.

For a **new Windows checkout**, use:

```powershell
.\.isolation\portable\create_environment.ps1
.\.venv\Scripts\python.exe -B .isolation/portable/check_lock.py
.\.runtime\uv\uv.exe --offline pip check --python .venv/Scripts/python.exe
```

The installer obtains a project-local Python and creates `.venv`, `.runtime` and the required empty data/output folders. It refuses an existing environment, uses copy-based installation, and installs the reusable offline startup guard. It does not install drivers or change global Python/CUDA. A compatible NVIDIA driver is required for GPU execution; CPU operation remains available for supported tools.

The current working environment was preserved during repository initialization. A second clean dependency installation was not run. See [ISOLATED_USAGE.md](ISOLATED_USAGE.md) and [portable isolation tools](.isolation/portable/README.md). `scripts/setup.ps1` is the earlier M1 installer; use the portable isolation installer for new installations.

### Model assets

Weights are deliberately excluded from Git. Obtain **`yolo26n-seg.pt`** from the official [Ultralytics YOLO26 documentation](https://docs.ultralytics.com/models/yolo26/) and **`mobile_sam.pt`** from the official [MobileSAM documentation](https://docs.ultralytics.com/models/mobile-sam/). Place them in `models/` with those exact names. Follow the upstream download links rather than loading arbitrary third-party checkpoints. Review the upstream terms separately; this repository adds no code license.

Model-loading helpers require explicit local files. The offline guard prevents Python runtime downloads. Dataset/model downloads must be performed explicitly before running integration commands.

## Dataset Sources

| Dataset / attribution | Version and task | Status |
|---|---|---|
| [Farzad — Pothole_Segmentation_YOLOv8](https://universe.roboflow.com/farzad/pothole_segmentation_yolov8/dataset/1) | v1, YOLO segmentation polygons | Imported and audited; human review pending |
| [Final Detections — SB_CW_USBv1](https://universe.roboflow.com/final-detections/sb_cw_usbv1) | v1 original / v3 available, bounding boxes | Integration pending; verify actual export before mapping |
| [SpeedBumps — Speed bumps detection](https://universe.roboflow.com/speedbumps/speed-bumps-detection-61eef/dataset/7) | v7, bounding boxes | Integration pending |

The sources declare **CC BY 4.0**; retain provider, URL, version, license, source class, and transformation history in local metadata. Recheck the downloaded export's license files. Dataset licenses and upstream dependency/model licenses are separate from any future repository code license. No dataset images, exports, real annotation manifests, or trained weights are distributed here.

The related [Farzad Kaggle notebook](https://www.kaggle.com/code/farzadnekouei/pothole-segmentation-for-road-damage-assessment) is a notebook reference, not the dataset archive.

## Dataset Preparation

The final target classes are fixed:

```yaml
names:
  0: pothole
  1: speed_bump
```

Map `Pothole` to `pothole`; map marked/unmarked bump classes to `speed_bump` after validating the actual source labels. Keep subtypes in metadata, not additional model classes. Crosswalk-only source classes do not automatically establish valid negative images.

```text
.isolation/portable/    reusable setup and runtime guard
scripts/               inspection, conversion, masks, review, validation, inference
configs/               two-class data and short training configuration
tests/                 foundation, import-security and portable-guard tests
docs/                  portable project notes
# Local-only assets, intentionally absent from the repository:
datasets/raw/          ZIPs and unchanged extracted source files
datasets/staging/      audit candidates, review manifests and galleries
datasets/processed/    explicitly human-reviewed published versions
annotations/           proposed / reviewed / rejected records
models/                locally obtained weights
experiments/           generated inference and training outputs
.runtime/              interpreter, caches and temporary files
```

Inspect and import a locally obtained Farzad ZIP into new output names:

```powershell
.\.venv\Scripts\python.exe -B scripts/inspect_dataset.py --root datasets/raw --output reports/inventory-new.json
.\.venv\Scripts\python.exe -B scripts/import_farzad_m21a.py --zip datasets/raw/YOUR_FARZAD_EXPORT.zip --run-id farzad-review-new --report reports/farzad-audit-new.md
```

The Farzad importer checks ZIP paths/CRC, image decoding, classes, polygon geometry, duplicates, augmentation families, and cross-split similarity. It preserves original files, normalizes only redundant polygon vertices, and creates a 20-sample static review gallery. Existing segmentation annotations are used directly; MobileSAM is not used to regenerate them.

For detection boxes, `convert_annotations.py` / `convert_coco.py` create prompts and preserve provenance. `propose_masks.py` generates mask proposals from local MobileSAM weights; SAM does not assign road classes. `visualize_annotations.py` renders the resulting records. RLE/multipart cases unsupported by the converters must not be treated as a single valid contour.

Review every retained mask against the original image. Mark proposals as pending, rejected, or requiring correction until a human explicitly signs them. The gallery exports decisions but does not publish a dataset. `publish_reviewed.py` requires `status: approved`, `reviewer`, and `reviewed_at`; gallery decision JSON is not directly a signed publication record.

```powershell
.\.venv\Scripts\python.exe -B scripts/publish_reviewed.py --records annotations/reviewed/example.json --output datasets/processed/reviewed-new
.\.venv\Scripts\python.exe -B scripts/validate_dataset.py --root datasets/processed/reviewed-new --output reports/validation-new.json
```

Keep video/drive, exact-duplicate and augmentation families within one split. Resolve perceptual-similarity flags with human review. Unknown grouping must be quarantined. The eventual 70/15/15 split target is subordinate to leakage prevention. Empty labels need explicit human confirmation that both target classes are absent.

## Training

Real pothole/speed-bump model training has not started and is not authorized by repository initialization. `scripts/train.py` requires the exact two-class mapping, a signed reviewed manifest, valid train/validation/test data and local weights. The current configuration limits training to 3 epochs, with `workers=0`, no dataset caching and AMP disabled. Longer training needs a separate decision.

When a complete reviewed dataset is ready, `configs/data.yaml` must point to that dataset. The following is a future command, not a claim that data is ready:

```powershell
.\.venv\Scripts\python.exe -B scripts/train.py --data configs/data.yaml --weights models/yolo26n-seg.pt --name road-smoke-new
```

`scripts/smoke_test.py` is a separate generic COCO8 integration tool. It can download missing COCO data outside an offline guard and runs short training; it is not a unit test or a measure of road accuracy. Do not run it implicitly.

For generic, explicitly labeled inference with an existing local image:

```powershell
.\.venv\Scripts\python.exe -B scripts/predict.py --weights models/yolo26n-seg.pt --source datasets/raw/local-example.jpg --output experiments/generic-demo-new --generic-demo --device cpu
```

Without `--generic-demo`, inference requires weights with the verified two-class road mapping. Image, video and OpenCV camera sources are supported; CSI/embedded hardware is not validated. `evaluate.py` and `benchmark.py` provide separate evaluation and performance tools.

## Testing

Choose a new temporary output name on every run:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp .runtime/tests-fresh-name
```

The 15 M1 foundation tests and the 28 Farzad import tests cover annotation validity, human-review gates, serialization, safe extraction, class mapping and similarity grouping. Portable-guard tests cover project-local writes, protected paths and the exact Windows NUL exception. See [repository policy](docs/REPOSITORY_POLICY.md) for publication checks. The detailed initialization report is generated locally under ignored `reports/`.

The static-gallery JavaScript can be checked against a generated 20-card gallery:

```powershell
node scripts/test_farzad_gallery.cjs datasets/staging/YOUR_RUN/gallery/index.html
```

Historical integration verifiers require local COCO8 images, both weights and fixture video. Their output names must be unused; keep historical verification files for reference rather than replaying their output names. New data-free unit tests do not require images, weights, CUDA or network access.

## Current Progress

- **M1 complete:** segmentation tools, human-review gates and 15 foundation tests.
- **M2-0 complete:** isolated Python/runtime, CUDA tensor, YOLO, MobileSAM and image/video integration verified locally.
- **Farzad M2-1A audited:** 780 images (720 train / 60 validation), 2,047 geometrically valid polygons and no corrupt images/missing labels. These are augmented images, not 780 independent originals.
- 300 filename-based source families were found. A visually suspicious cross-split pair and broad-mask concerns require human resolution; 17 images are in the priority review queue.
- **Human-approved masks: 0.** The speed-bump sources are not integrated. The final two-class dataset and road model are not ready.

Local historical reports remain on disk but are excluded from Git because they contain machine-specific paths and inventories. [Project status](docs/PROJECT_STATUS.md) summarizes portable results without redistributing data.

## Roadmap

1. Resolve Farzad review decisions, suspicious masks and cross-split related images.
2. Integrate marked/unmarked speed-bump sources and review MobileSAM proposals.
3. Publish a signed two-class dataset with group-safe train/validation/test splits.
4. Train YOLO26n-seg after explicit approval, then evaluate on independent road data.
5. Investigate temporal processing, risk estimation and audio warnings.
6. Evaluate export, embedded performance and real-vehicle behavior before deployment.

## Safety Limitations

No road accuracy, operational safety, real-time embedded performance or real-vehicle reliability claim is made. Geometric polygon validity does not establish semantic annotation quality. Dataset leakage and source bias can invalidate metrics. This prototype must not be relied on for driving decisions.

No repository license is included at this stage. Third-party data, packages and weights retain their respective terms.
