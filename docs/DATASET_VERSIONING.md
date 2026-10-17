# Dataset / review versioning policy

Dataset ZIPs, images/videos, raw/staging/processed exports and large galleries remain local and are transferred manually. They are not uploaded, copied into model files, embedded in examples or hidden in source. Exact source/version/hash/license registry: configs/dataset_sources.json. Original bytes and identifiers are immutable; conversions go to new output paths. Target classes stay 0:pothole and 1:speed_bump; detection prompts are not polygons.

Small portable review/revision snapshots under review-history/ are the intentional exception for JSON metadata, not dataset payload. Each snapshot index records original and portable SHA256. Machine-specific paths are removed in the copy; originals remain unchanged locally. Snapshots contain source identities and geometry, requiring separately transferred matching images/annotations to restore. Restore defaults to dry-run and never overwrites an existing revision.

Assign nonoverlapping source families to developers. Same-record concurrent numeric revisions require explicit resolution retaining both branches, not last-write-wins. Human review is independent of technical leakage/correction holds. pic-149 rejection, pic-288 correction and pic-142/pic-88 split holds persist. No test or migration approves masks or publishes a training set.

Code/config/JSON/schema/docs use normal Git. Six owner-authorized model/checkpoint paths also use normal Git because every file is below 100 MiB; SHA256 is checked by the index audit. LFS storage/transfer is zero, budget authorization zero. Any later large model requires a new size/license/quota decision. There is no wildcard binary/data allowlist.

Private originals of historical reports, checkpoint args, environment/cache and rollback backups remain local. Sanitized milestone Markdown copies under docs/development-history are clearly historical and hash-indexed. Shared JSON must use project-relative paths. No historical metadata is automatically resumed. M2-1C and the final combined training data remain unfinished; exact final/pilot staging currently needs a manual bundle as documented in DATASET_SETUP.md.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
