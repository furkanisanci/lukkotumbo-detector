# Project status

As of 2026-10-17, the project is a dataset and model-integration foundation, not a
trained road-hazard system.

| Milestone | Observed result |
|---|---|
| M1 foundation | Annotation tools, signed review gate, inference and 15 unit tests |
| M2-0 runtime | Local CUDA tensor, YOLO26n-seg, MobileSAM and image/video checks passed |
| Farzad v1 import | 780 images: 720 training and 60 validation; no test split |
| Source labels | 2,047 geometrically valid polygons mapped to `0: pothole` |
| Basic file checks | No missing labels, corrupt decoded images or exact pixel duplicates |
| Augmentation | 240 filename families have 3 variants; 60 have 1 image |
| Review | All 780 images pending; 17 priority-review images; human approved: 0 |
| Leakage | One cross-split visual-similarity candidate, affecting 4 family images |
| Other classes | Speed-bump sources not integrated; final two-class data incomplete |
| Road training | Not started |

The filename families are inferred provenance, not independently verified original
image identities. Conservative similarity grouping yielded 295 connected groups;
that is not a verified unique-photo count. Some broad masks require semantic
correction despite valid polygon geometry. The original 20-sample gallery was
superseded locally by a second gallery that avoids known similarity-family repeats.

Source archives, unchanged extracted originals, staging candidates, review records,
galleries and historical reports remain local. Git excludes them to avoid publishing
data and machine-specific inventories. Re-running the importer uses a new run ID
and report filename; it does not overwrite previous review artifacts.

Review decisions must be checked and converted to explicitly signed M1 records
before publication. A gallery decision does not automatically approve an entire
source family or dataset. Missing targets, driving groups, source bias and leakage
still need human resolution before a combined pilot can be trained.
