# Dataset setup — manual transfer, no dataset upload

All paths are relative to this independent main checkout; Windows usernames are not part of the contract. The owner transfers the ZIPs separately. Do not place this checkout inside another repository or reuse another project's environment.

## Exact source exports

| Source | Version | Images | Observed archive / SHA256 |
|---|---:|---:|---|
| [Farzad Pothole Segmentation](https://universe.roboflow.com/farzad/pothole_segmentation_yolov8/dataset/1) | 1 | 780 | Farzadpotholedataset.zip / 5f637c1bba3787629b836ce5f49d177104de2cfa96a67dc869cab7c1f140faf1 |
| [SB_CW_USBv1](https://universe.roboflow.com/final-detections/sb_cw_usbv1/dataset/3) | **3** | 8,628 | SB_CW_USBv1.v3i.yolo26.zip / 6f716114686b96a14b2d947475a97ba7f4a4aa88f5b9add705532e057d5b7123 |
| [Speed Bumps Detection](https://universe.roboflow.com/speedbumps/speed-bumps-detection-61eef/dataset/7) | 7 | 2,062 | Speed bumps detection.v7i.yolo26.zip / a755043ebae8300013a3cc5572b2cc4064a485279d3be315af620aaf073e9b8f |

Each export metadata declares CC BY 4.0. Preserve its original README/YAML, provider/version/source URLs, license link and transformation notices in manual transfers. These rights do not replace package/model terms. The current actual filenames are documented, not assumed by the verifier: ZIPs are identified by SHA256.

## Local manual annotation

For a standalone labeling seat, follow the [team annotation guide](TEAM_ANNOTATION_GUIDE.md).
The portable Windows app or a source build can open a privately supplied folder
or ZIP in an independent workspace without preparing the full Detector dataset.
Farzad includes polygons. Both speed-bump sets include bounding boxes. Use the
registered source archive or an owner-assigned subset with its own checksum and
assignment manifest. Use an individual workspace and a private handback.

## Detector integration on a new computer

Clone with submodules, install the portable main environment and verify models as in README. Create local folders and put the manually obtained ZIPs into datasets/raw (never stage them):

```powershell
New-Item -ItemType Directory -Force datasets/raw,datasets/staging,datasets/processed,annotations/desktop-review,reports | Out-Null
.\.venv\Scripts\python.exe -B scripts/verify_dataset_archives.py
```

Exactly one matching ZIP per registered hash is required. Renaming a ZIP does not change its source identity. Keep extracted filenames, including complete .rf. suffixes, unchanged. Normal/unmarked bump source classes both map to target 1:speed_bump; Farzad Pothole maps to 0:pothole. No third class is created.

## Rebuild baseline imports

Only run these on a new data workspace. Existing output names are intentionally refused. First locate the Farzad ZIP from checksum output, then:

```powershell
.\.venv\Scripts\python.exe -B scripts/import_farzad_m21a.py --zip datasets/raw/Farzadpotholedataset.zip --run-id farzad-m21a-20261016 --report reports/farzad-import-NEW.md
.\.venv\Scripts\python.exe -B scripts/prepare_annotator_m21b.py --run-id annotator-m21b-20261017 --farzad-manifest datasets/staging/farzad-m21a-20261016/pending-review-manifest.json --review review-history/m2-reviewed/farzad-review.json
```

Use the actual verified filename if it differs. The importer safely extracts original files into a new source folder, validates CRC/polygons/classes/image decoding and creates separate review candidates. Existing source segmentation is used directly; MobileSAM does not regenerate Farzad masks. Speed-bump archives are discovered by export metadata; duplicate identical YAML is handled narrowly. Data remains local.

The resulting baseline desktop-manifest.json can be validated without changing data:

```powershell
.\.venv\Scripts\python.exe -B scripts/validate_desktop_manifest.py --manifest datasets/staging/annotator-m21b-20261017/desktop-manifest.json --output reports/desktop-validation-NEW.json
.\tools\annotator-desktop\run.ps1 -Manifest datasets/staging/annotator-m21b-20261017/desktop-manifest.json
```

The full training-dataset validator is a DIFFERENT contract: scripts/validate_dataset.py expects an explicitly approved manifest.json under the published images/train, labels/train structure with all splits/classes. Desktop drafts and bbox prompts are not an approved training set. Do not invoke publish/train to make validation pass.

## Exact current state versus baseline regeneration

Three ZIPs reproduce original source bytes. Import scripts reproduce baseline audit/adapter outputs, but current pending-review-manifest-v2.json, conservative-family adjustments, final/pilot manifests and reviewed SAM pilot output include subsequent local work. **The current final/pilot state is not claimed bit-for-bit reproducible from only the three ZIPs.** M2-1C is incomplete; migration does not silently complete it or rerun pilot proposals.

For the exact current desktop integration state, manually transfer the local dataset bundle preserving these relative paths: unchanged extracted sources; Farzad pending-review-manifest-v2.json and its audit/group metadata; annotator desktop-manifest-final.json, desktop-pilot-manifest-final.json and associated source/proposal audit metadata. The whole datasets/raw and datasets/staging trees can be transferred outside Git. Do not transfer .venv/.runtime caches or use historical checkpoint args for automatic resume. Compare source SHA256 and record/image IDs; validate the transferred final manifest (expected 11,470 records). A failed topology/source check requires human review, not automatic approval.

## Human review and revisions

review-history/m2-reviewed/index.json lists original and portable SHA256 values. The small Farzad review has 20 decisions (19 reviewed, 1 rejected); two user draft revision snapshots are separately versioned. These contain no images. They require matching source image IDs, source annotation bytes, dataset-source/version and current manifest to render/restore meaningfully.

For a NEW workspace with matching manually supplied source files and final manifest:

```powershell
.\.venv\Scripts\python.exe -B scripts/restore_review_history.py --index review-history/m2-reviewed/index.json --manifest datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json
# Inspect dry-run; only then, on a new destination:
.\.venv\Scripts\python.exe -B scripts/restore_review_history.py --index review-history/m2-reviewed/index.json --manifest datasets/staging/annotator-m21b-20261017/desktop-manifest-final.json --apply
```

Restore refuses existing revision paths and mismatched checksums/identities/annotations. It never overwrites the owner's current originals. Raw human decisions and correction/split holds stay separate; no draft becomes approval. Assign different source families to developers and resolve conflicting numeric revisions manually.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
