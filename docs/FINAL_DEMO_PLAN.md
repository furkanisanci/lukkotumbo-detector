# LukkoTumbo Detector final demo

**CMSE 473 · Group 16 · 18 December 2026 · `develop/final-demo`**

Aim for a working demonstration on **19 December**, a recorded and checked
presentation on **20 December**, and submission by **21 December**. A reviewer
should be able to open an unseen road scene, inspect a prediction and trace a
detected hazard to a saved event. The full design covers potholes and speed bumps.

## Start here

| Question | Current answer |
|---|---|
| Where are we? | Planning and source review complete. No new runtime tests, training, model results or demo recording on this branch. |
| What comes first? | **D1**. Inventory team exports, resolve conflicting labels and count independent scenes by class. In parallel, start **D2** on a local sample without waiting for weights. |
| What is blocked? | **D3** needs reviewed data, an available training machine and a confirmed run configuration. No project-trained weights have been verified. |
| What should stay unchanged? | `main`, the Annotator pin, original exports, previous runs and the report's original milestone dates. |
| What can we show today? | The repository and historical inspection evidence. Demonstrate a feature as working only after reproducing it on the selected build. |

Read [AGENTS.md](../AGENTS.md) and [the checkout guide](../ISOLATED_USAGE.md).
Check the actual checkout before editing. The branch started at Detector
`dfa0f16837debb3ab515d1cc45e6c9c810c705c8` on 18 December.

```powershell
git status --short --branch
git log -3 --oneline
git ls-tree HEAD tools/annotator-desktop
```

Keep the next change small and reviewable. This plan records intended work.
It grants no permission to download datasets, start long training, upload
private material or merge into `main`.

## Milestones for two available contributors

These are proposed assignments and target dates. The data lead owns review and
model evaluation. The application lead owns the UI, event log and recording.
Each reviews the other's demo results. Neither depends on a third developer.
The D numbers belong to this checklist. Keep the research milestones in
[the previous handoff](CODEX_PROJECT_HANDOFF.md) and course milestones M5–M7 separate.

| ID | Target | Lead | Status | Evidence needed to finish |
|---|---|---|---|---|
| D0 · Baseline | 18 Dec | Both | Done | Branch created from the recorded commit, source inspected, plan linked. |
| D1 · Data | 18 Dec, first | Data | Next | Counts by class and split, conflict decisions, reviewed manifest and validation result. Keep unresolved items out. |
| D2 · Preview | 18 Dec, parallel | Application | Next | A local image and short MP4 open. Start, stop and invalid inputs work. A missing model gives a visible message. |
| D3 · Road model | 18–19 Dec | Data | Waiting for D1 | Record run settings, checkpoint hash, class map and validation results. Reopen weights and predict on a separate demo image. |
| D4 · Integration | 19 Dec | Application | Fixtures after D2, model after D3 | Run the chosen input through the UI. Compare a saved event to its CSV row. Verify one event for repeated sightings if tracking works. |
| D5 · Test and rehearse | 19 Dec, evening | Both | Planned | Select the highest working demo level below. Save a repeatable run, failed cases, limitations and a backup capture. |
| D6 · Record and deliver | 20 Dec, 21 Dec buffer | Both | Planned | Review the 15-minute recording, slides and report against the same build. Track actual submission separately. |

**First working session.** The data lead should produce a read-only inventory
and a conflict list before merging anything. The application lead should check
the [local setup](../.isolation/portable/README.md), verify the selected host
and collect a cleared image and a short road clip. For the preview, use a
local file picker, media view, settings and Start/Stop. A working model must
be optional for preview. Keep any fixture-driven events in a visibly separate
test session. Start with one window and defer cosmetic refinements.

**Decision on 19 December at midday.** If the first road-model run is still
blocked, rehearse the fallback immediately while resolving data or runtime
issues. Prioritize a verified image prediction over tracking and audio. After
the evening rehearsal, reserve 20 December for fixes, recording and review.

## What exists and what to build

| Area | Starting point | Next change |
|---|---|---|
| Annotation | The separate [Annotator repository](https://github.com/furkanisanci/lukkotumbo-annotator) is pinned at V1.5.1, `57d32c8`. A local V1.5.3 save fix reports the same base with uncommitted changes. | Retain export provenance. A fresh clone cannot reproduce that local fix from the pin alone. Use reviewed exports without requiring an editor rebuild. |
| Training data | [Publication](../scripts/publish_reviewed.py) writes a new dataset. [Validation](../scripts/validate_dataset.py) checks its manifest, classes, polygons, duplicate images and source groups. | Convert approved records into the expected format. Quarantine conflicts. Archive the split manifest privately. |
| Model | [Training](../scripts/train.py) enforces exactly three epochs for M1. [Model loading](../scripts/common.py) checks the two class names. [Evaluation](../scripts/evaluate.py) accepts validation or test. | Keep the M1 check. Add a separate configurable training entry point for the approved run. Use validation for model and threshold selection. Reserve test for final evaluation. |
| Media | [Prediction](../scripts/predict.py) reads images and video, writes `prediction.jpg` or `prediction.mp4` and per-frame `frames.jsonl`. | Reuse the frame logic behind a Figma-style preview. Add source timestamps, threshold controls, status and error handling. Label offline playback clearly. |
| Events | The baseline records frame predictions. A Detector UI, tracking, distance, warnings, SQLite and CSV are pending. | Implement an event keyed by session and occurrence. Start with one local record and CSV export. Add same-class mask matching across source time, then warning history. |

The [historical M1 check](development-history/M1_STATUS.md) used generic COCO
data. The two bundled weights serve general segmentation and MobileSAM.
Neither establishes road detection. The earlier report mentions a local D2
preview. Its source is unverified in this checkout. Reuse it if available
after comparison. The preview milestone above can proceed independently.

## D1 data decisions

1. Follow the [team handback guide](TEAM_ANNOTATION_GUIDE.md). Inventory
   independent copies of each delivery. Keep relative source identities,
   revisions, image and label hashes. Preserve competing versions for review.
2. The 17 December local snapshot covered **1,869** working pairs from two
   folders. It had 1,450 train, 419 test and no validation entries. Only 10
   train images had a pothole label. All pairs awaited review. **39** images
   were byte-identical across train and test, **31** with different TXT bytes.
   Recount after collecting team exports. These figures are separate from the
   report's targeted review of 13 source pairs.
3. Use [the project dictionary](../configs/data.yaml) for reviewed polygons.
   Both raw bump archives use IDs 0 and 1 for bump variants. Map both to
   `1 speed_bump` on raw import only. Preserve `0 pothole` in reviewed exports.
   Review rectangle-derived polygons and empty labels visually. A saved
   drawing or a complete file pair alone cannot establish approval.
4. Group by original recording or scene family before splitting. Keep a
   separate demo clip. Require train, val and test, with both classes in train
   and val for this pipeline. Record unavailable class metrics explicitly.
   If potholes are scarce, check the registered Farzad source and team labels.
   Do not relabel bumps as potholes or bypass validation to meet a date.

## D4 and D5 demo decisions

Choose the strongest **reproduced** option by 19 December evening.

| Available evidence | What to show | What remains open |
|---|---|---|
| Road weights and a working clip | Open a short unseen clip, inspect masks and scores, follow one hazard, compare the SQLite event and CSV. | Only claim tracking, audio and timing that were observed and tested. |
| Video works slowly | Process a short clip offline, then replay its saved output and show matching frame records. | Measure processing time separately from playback speed. |
| Road weights work only on images | Run a held-out hazard image and a normal-road control. Show each supported class. | Video continuity, tracking and warning lead remain unverified. |
| No usable road weights | Demonstrate a verified Annotator export, data validation and any working preview. Label a controlled warning example as simulation. | Report incomplete Detector scope. Do not present ground truth or generic COCO masks as road predictions. |

Use the v0.4 report sections 4.2.9, 5.2, 6.2 and 7 when choosing screenshots,
tests and user instructions. Start with the following checks and keep expected
and observed outcomes separate.

| Cases | Check |
|---|---|
| TC-01–03 | Open video, reject invalid settings and verify model load. Also check the missing-weight error. |
| TC-04–07 | Compare pothole and bump masks to references. With threshold 0.70, reject 0.700 and accept 0.701 before rounding. |
| TC-08–10 | Without calibrated range, display unavailable distance and time and suppress distance-based alerts. In a separate simulation at 36 km/h, 20 m gives 2.0 s and no alert at a 2.0 s limit. At 18 m, 1.8 s triggers an alert. |
| TC-11, 14, 15, 21, 22 | Retain an unalerted event. Match repeated sightings to one row, distinguish two hazards, preserve alert history and compare CSV IDs and counts. Check one initial sound request per qualifying occurrence. |
| TC-20, 23–26 | Verify split independence and report per-class mask metrics. Measure throughput, latency and warning lead separately. The [benchmark](../scripts/benchmark.py) alone cannot establish end-to-end video timing. |

The report targets mask recall of at least 0.75 per class, at least 15 FPS,
latency at most 150 ms and lead time of at least 1.5 s at simulated 40 km/h.
These remain unmeasured here. A lead-time test needs an independent arrival
reference. Keep the 36 km/h arithmetic example separate from that test.

## Handoff after each session

Update the current answer and milestone status above. Append a dated row here
with the tested revision, what actually happened, an evidence reference and
the next action. Use run IDs and relative paths. Keep datasets, personal paths,
recordings, local databases, logs and custom weights outside Git.

| Date | Revision or run | Observed result | Next action |
|---|---|---|---|
| 18 Dec 2026 | `dfa0f16` | Inspected source and configuration. Identified the training limit and missing Detector features. | Start D1 and D2. |

For the recording, reserve about three minutes for a real program walkthrough.
Include the user guide, algorithm, actual libraries, executed tests and project
management evidence. Explain one decision from the check sheet or Pareto
analysis. Separate completed activities from planned surveys or votes. If a
member cannot record their required 3–4 minute segment, seek instructor
guidance early. The two-person development plan does not change course rules.
