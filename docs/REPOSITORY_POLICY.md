# Repository publication policy — revised migration

## 19 December 2026 · Narrow distribution update

The GitHub repositories were observed as public. The team confirmed
permission to publish the [Windows 1.5.3 package](ANNOTATOR_1_5_3.md)
on the Detector branch. Only the exact reviewed archive path, size
and digest are allowed by the index checker. The pre-training scripts,
blank review templates and aggregate documentation contain no datasets.
Training archives, exports, review payloads and private runtime data
remain excluded. The earlier migration policy follows for context.

Source, tests, portable configuration/docs, anonymized examples/schemas and small portable review/revision JSON may be published to the two PRIVATE project repositories. Annotator source has one authority in its repo and is referenced by a main submodule. Distribution authority was explicitly confirmed by the owner; credentials/contracts remain private.

Datasets and their archives/images/videos, raw/staging/processed exports, large galleries, local environments/cache/build output, original machine-specific reports, isolation inventories and backups are never staged. Originals stay on disk. Small review snapshots live only under review-history/ and are checksum-indexed, not hidden inside dataset folders.

Two exact checksum-approved base model paths are normal Git blobs below 100 MiB. LFS is not used and its spending authorization is zero. No wildcard weight upload is allowed. Pre-push checks inspect actual staged blobs: path allowlist, exact weight checksum, size limits, token/private-key/credential/path scan, submodule SHA/remote/private visibility, and diff --cached --check. Binary models are hash-validated without unpickling.

Historical reports shared under docs/development-history are sanitized copies. Original hashes and derivative hashes are recorded in configs/development_report_sources.json. They describe historical milestones, not current clean-clone proof. New integration tests must use explicit local data/model/output paths; no automatic checkpoint resume, training or publication occurs.

Use feature branches and PRs; no force push/history rewrite. Annotation conflicts preserve both versions for explicit human resolution; never silently overwrite a record. See COLLABORATION_GUIDE.md and DATASET_SETUP.md.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
