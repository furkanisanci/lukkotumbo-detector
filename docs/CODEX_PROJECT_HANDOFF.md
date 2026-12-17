# Codex project handoff

**Working on the December final demo?** Read the
[active plan](FINAL_DEMO_PLAN.md) first. It tracks work on `develop/final-demo`.
The V1.5.1 and M2-2A notes below describe the starting point on `main`.

LukkoTumbo Detector prepares two-class road instance segmentation for a future
driver warning system. Targets are `0 pothole` and `1 speed_bump`. Detector
owns Python/PyTorch/Ultralytics YOLO26n-seg, dataset validation, MobileSAM bridge
and packaging of approved training data. The .NET 10/Avalonia Annotator edits
polygons and records review decisions offline.

## Checkouts and revision references

- [Detector](https://github.com/furkanisanci/lukkotumbo-detector) uses `main`.
  The authoritative local root is the checkout containing `AGENTS.md`.
  The pre-V1.5.1 verified Detector baseline was
  `99f530f1bf4065051b4dd22eb924f653bb34d4d7`. The current Detector commit is
  read from Git so this document can travel with the commit that introduces it.
- [Annotator](https://github.com/furkanisanci/lukkotumbo-annotator) uses `main`.
  Work only in `tools/annotator-desktop/` under Detector. The parent records its
  authoritative release SHA as a gitlink. The verified V1.5.1 Annotator SHA is
  `57d32c8e1d2e6cdf7174ba0973365fcdd3270a9b`. The previous V1.2 pin was
  `c20ee0960d0731725b701e58c53241023a37f869`.

```powershell
git rev-parse HEAD
git ls-tree HEAD tools/annotator-desktop
git -C tools/annotator-desktop rev-parse HEAD
git ls-remote origin refs/heads/main
git -C tools/annotator-desktop ls-remote origin refs/heads/main
```

Read [AGENTS.md](../AGENTS.md), check the worktrees and fetch both remotes.
Treat their files and commits as authoritative. Keep private datasets, local
reports, workspaces and caches outside Git. Test writes in new isolated
fixtures. Publish the Annotator commit before advancing the Detector pin.

## Version and data

Annotator V1.5.1 supports portable Windows x64, folder and ZIP import, image-only
labeling, one active dataset, eight resize handles, polygon vertex editing,
Undo/Redo, Ctrl+S and automatic draft saving on navigation and normal close.
Save failures block navigation and keep the current edit. Resume restores saved
revisions. MobileSAM is optional and its proposals require human review.

| Source export | Images | Source format |
|---|---:|---|
| Farzad Pothole v1 | 780 | Segmentation polygons |
| SB_CW_USBv1 v3 | 8,628 | Detection boxes |
| Speed Bumps Detection v7 | 2,062 | Detection boxes |

The archives and sources remain local. See [dataset setup](DATASET_SETUP.md)
for registered hashes and [team handback](TEAM_ANNOTATION_GUIDE.md) for identity,
conflict and duplicate handling. Versioned draft JSON in
`annotations/desktop-review/` is authoritative. `annotations/.local-session/`
holds private resume metadata. Complete checksum-bound outputs and exports live
under `datasets/working/labeled-output/`. The immutable import copies and
registered manifests use `datasets/imports/`. Keep draft, human review,
geometry validation, source-family quarantine and training approval independent.

## Research roadmap at the V1.5.1 handoff

See [verification summary](GITHUB_SYNC_V1_5_1.md) for current evidence and the
ignored original V1.5.1 status report in `reports/ANNOTATOR_V1_5_1_STATUS.md` for
historical Windows input results. Physical user acceptance on representative
road images and teammate machines remains pending. Relevant scripts include
`scripts/prepare_annotator_m21b.py`, `scripts/annotator_sam_job.py`,
`scripts/sam_geometry_v2.py`, `scripts/validate_desktop_manifest.py`,
`scripts/validate_dataset.py`, and the Annotator `run.ps1` and `publish.ps1`.

The proposed next research step was **M2-2A — Representative MobileSAM Batch Pilot, Human Annotation Review
and First Two-Class YOLO Training Dataset Preparation**. Plan a controlled
100–200 image speed-bump pilot, measure valid and invalid contours, assign
human corrections by source family, and validate a small approved two-class
train/validation/test set with family leakage checks. The existing ten-image
pilot has 3 geometry-valid proposals and 7 correction cases. Semantic review
remains open. A custom road model has yet to be trained. Full-dataset MobileSAM
and YOLO training require a later authorized milestone.
