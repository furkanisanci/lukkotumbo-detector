# Project status

For the CMSE 473 delivery on `develop/final-demo`, use the
[final demo plan](FINAL_DEMO_PLAN.md) for current status and next steps.

## Detector baseline on 6 December 2026

The current Annotator release is **V1.5.1**. See the [verification summary](GITHUB_SYNC_V1_5_1.md)
and [project handoff](CODEX_PROJECT_HANDOFF.md) for the current toolchain,
automatic draft workflow and known gaps. Ten frozen SAM pilot cases remain
under semantic review. The next milestone is a representative 100–200 image
M2-2A pilot, human annotation review and a validated two-class dataset. A custom
road model remains untrained.

## Historical checkpoint, 2026-10-17

M1 foundation and M2-0 runtime integration passed. Farzad v1: 780 images, 2,047 valid source polygons; 19 reviewed / 1 rejected / 760 pending human decisions. Two speed-bump detection exports were audited (SB v3 8,628, Speed Bumps v7 2,062), with review-only SAM pilot proposals. The desktop manifest contains 11,470 records locally. Technical correction/split holds remain separate; no training approval is inferred from test results.

Annotator V1/V1.1 supports polygon editing, atomic draft revisions, reliable Ctrl+S, focus-aware navigation and human gates. The owner reported 6/6 manual acceptance. Source is now maintained in the private annotator repository; main pins its submodule SHA. Data-free tests use generated synthetic imagery. Real MobileSAM inference uses main Python through an explicit workspace contract.

Datasets are manually transferred, never uploaded. Small portable review/revision snapshots and two approved base model files are tracked; original data/reports/records and backups remain intact locally. Models are normal Git, not LFS. Details: DATASET_SETUP.md, COLLABORATION_GUIDE.md, DATASET_VERSIONING.md and REPOSITORY_POLICY.md.

M2-1C geometry improvements, final combined segmentation data, road-model training (M3), temporal tracking, risk/audio and deployment are incomplete. No work in those stages is automatically started by migration. Sanitized milestone reports are in development-history/; their historical counters should not be mistaken for current migration validation.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
