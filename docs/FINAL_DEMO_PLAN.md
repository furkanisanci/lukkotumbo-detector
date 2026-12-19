# LukkoTumbo Detector final demo

**CMSE 473 · Group 16 · 19 December 2026 · `handoff/annotator-153-pretraining`**

[Portable Annotator 1.5.3](ANNOTATOR_1_5_3.md) · [Pre-training handoff](EGITIM_ONCESI.md)

Aim for a working demonstration on **19 December**, a recorded and checked
presentation on **20 December**, and submission by **21 December**. A reviewer
should be able to open an unseen road scene, inspect a prediction and trace a
detected hazard to a saved event. The full design covers potholes and speed bumps.

## Start here

| Question | Current answer |
|---|---|
| Where are we? | **D1 closed. D3.1 data release verified.** Group 16 confirmed acceptance of the masks and the distinct night scenes on 19 December. The private release is `v7-g16-20261219`. No road training has started. |
| What comes first? | Use the new private `LukkoTumbo_D3_RTX4050.zip` and its own startup guide. Verify the ASUS runtime and CUDA. Continue D2 on Intel. The previous ADAY package is superseded. |
| What is blocked? | The target environment and pilot still need to be verified. Data acceptance does not authorize starting training. |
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
| D1 · Data preparation | 18 Dec | Data | Closed | Veri_v7 retained as the private source with 3,181 verified pairs, 736 groups and a decision history. |
| D2 · Preview | 19 Dec, parallel | Application | [UI plan ready](D2_ARAYUZ_PLANI.md) | A local image and short MP4 open. Start, stop and invalid inputs work. A missing model gives a visible message. |
| D3 · Road model | 19 Dec | Data | [D3.1 data verified](EGITIM_ONCESI.md) | Training and evaluation stay with the ASUS operator. Select on validation and evaluate once on test. |
| D4 · Integration | 19 Dec | Application | Fixtures after D2, model after D3 | Run the chosen input through the UI. Compare a saved event to its CSV row. Verify one event for repeated sightings if tracking works. |
| D5 · Test and rehearse | 19 Dec, evening | Both | Planned | Select the highest working demo level below. Save a repeatable run, failed cases, limitations and a backup capture. |
| D6 · Record and deliver | 20 Dec, 21 Dec buffer | Both | Planned | Review the 15-minute recording, slides and report against the same build. Track actual submission separately. |

**Next working session.** The data lead should verify the ASUS environment.
The application lead should follow the [D2 plan](D2_ARAYUZ_PLANI.md), check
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
preview. The separate v0.3.0 PySide6 source and its recorded test screens
were located and inspected. No app was run or imported into this checkout.
Verify the dependency differences and preview in isolation before reuse.

## D1 data decisions

**Current private candidate `Veri_v7`**. The private `SONUC.html` compares the
saved v6 and v7 labels. The six accepted proposals matched the review
file and the stored polygon hashes. Only six test labels changed.
All 3,181 images and 3,175 labels are byte-identical to v6. The 736 groups
retain their assignments. See `03_Kayitlar` for the local audit records.

| Split | Images | Pothole masks | Bump masks |
|---|---:|---:|---:|
| Train | 2,227 | 1,591 | 1,533 |
| Validation | 478 | 408 | 164 |
| Test | 476 | 463 | 339 |
| Total | 3,181 | 2,462 | 2,036 |

Cases 26 and 29 add missing right-side pieces. The 777, 790 and 840
frames exclude occluding motorcycle parts. Frames 710, 790 and 840 add
the distant row. Five added masks and six extra fragments increased
the six images from 20 to 31 rows. YOLO may count separated visible
fragments as distinct instances. Report this limitation in evaluation.
Do not use the test set for model selection.

There are 71 retained images with explicit mask decisions. Among the
other 3,110, 914 carry a historical correction flag. All source flags
and training approval fields are preserved. The private split remains
unapproved for training. The validation lighting caveat below still applies.

**Previous private candidate `Veri_v6`**. See the offline `SONUC.html` and
`03_Kayitlar` outside Git. The local `data.yaml` describes the candidate.
No training approval, release or model run was made. Keep the review data
private. Use separate reviewed copies and the project validator for D3.

| Split | Images | Pothole only | Bump only | Both | Negative | Pothole masks | Bump masks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 2,227 | 520 | 1,395 | 17 | 295 | 1,591 | 1,533 |
| Validation | 478 | 112 | 157 | 3 | 206 | 408 | 164 |
| Test | 476 | 112 | 298 | 3 | 63 | 463 | 328 |
| Total | 3,181 | 744 | 1,850 | 23 | 564 | 2,462 | 2,025 |

The ten follow-up answers matched the initial decisions and the proposed
label hashes. Cases 22, 35, 48, 49, 50, 58, 59 and 64 received the selected
labels. Cases 48 and 49 each retain three bumps. Cases 58 and 59 each use
two regions, near and far. Case 33 keeps its one original mask. Case 18
is on hold outside all splits. Case 16 remains excluded. Both originals
remain in v5. No selection was extended to namesakes.

All image bytes and 3,173 unchanged label files matched v5. All 4,487
polygons passed structural checks. There are 452 rectangles in 423 images.
All 736 groups stayed within splits, including the 1,443 positive pairs
with both images retained and all 22 reviewed negative groups. No two
retained images had identical decoded RGB pixels. Unknown scene overlap
is still possible. Use project split names when reporting metrics.
Validation contains 206 negatives from a single nighttime series (43.1%
of validation), while all train negatives come from one daytime series.
Inspect false positives separately. Keep test for final evaluation.

Of the 67 priority cases, 57 are unchanged and eight were corrected in v6.
The other 3,116 images have no mask decision from this review. Of those,
917 have a historical correction flag. Keep source approvals unchanged.

**Flag investigation.** The private `D1_917_Inceleme/SONUC.html` compares
the source boxes and v6 masks. All 917 came from A (819) and B (98).
Their import records had no label errors or correction flags. Saved
revisions show 840 redraw histories and 77 deletion histories with
confirmation of the remaining objects. The local editor sets the image
flag on deletion and can retain it after reconnecting a redraw. None of
the 969 masks had an instance-level warning. Dropping this cohort would
remove 694 of the 1,412 bump-positive training images.

Thumbnail inspection identified two possible missing right-side bump
segments and one frame with inconsistent stripe counting. Compare the
latter with the earlier decisions for cases 58 and 59 and three related
test frames from D outside the 917. The comparison is advisory. No labels,
splits, review decisions or approvals changed.

**Previous private candidate `Veri_v5`**. Exclude only source C, `labels.zip`
(2,062 images). Preserve the annotations from A, B, D and E exactly as
selected in v3. Rectangular polygons remain eligible, including 462 rectangles
across 427 images. All 73 prior conflict decisions are retained. The v4
shape filter is superseded. Do not apply it during training preparation.
The 3,183 pairs include 744 pothole-only, 1,853 bump-only, 22 mixed and 564
negative images. Keep the 942 source correction flags for review.
The inherited split proposal is 2,221 train, 211 validation and 751 test.
Keep earlier versions out of dataset discovery. Preserve v3 for audit.

**First quality review imported**. The private directory
`D1_Kalite_Kararlari` contains the original decisions, the new candidate
list, and `SONUC.html` with a comparison of the ten open records.
The 67 verified responses include 56 keeps, six fixes, four uncertain
records and one exclusion. Only the specific test image in case 16 was
excluded from the draft. Its three namesakes remain. All 736 groups
retain their previous assignments. The draft contains 2,228/478/476
images including eight open train and two open test records.
The other 3,116 images have no decision in this review.

The subsequent `D1-quality-followup-v1` decisions supersede the open
records in this historical draft. See v6 above for the result.

**First quality viewer**. The private file `D1_Kalite_Karari.html`
uses the `D1-mask-quality-v1` format. Match the returned file against the
viewer key, v5 inventory, grouped draft and each image and label hash.
The first 12 images cover eight earlier checks and four photos from positive
pairs 6 and 8. The 67 priority images also include both-class examples,
mask overlaps, very large masks and differences between aligned views.
These reasons overlap. The next list contains 128 additional images.
All 4,498 polygons passed the structural checks. Keep the 942 source
correction flags separate from human decisions. All 564 empty labels
have a negative confirmation in the selected source metadata.
Treat missing decisions as pending. Do not propagate an answer to other
variants or infer training approval from this review.

**Earlier private draft after the positive review**. See
`D1_Pozitif_Kararlar/SONUC.html` and `bolum_taslagi.csv` outside Git.
The source partitions came with the downloads. The project compares
its own grouped split. Keep all 49 previously queried images. The reviewer
marked 16 of 32 pairs as the same scene and 16 as unsure. Ten of the latter
have mirror notes. Keep both sides of those ten in train. Preserve the
remaining six uncertain answers and keep each pair together. The other
1,414 positive pair candidates were grouped conservatively without a
human decision. All 1,446 pairs and 22 negative review groups stay within
partitions. This check covers known candidates only.

The 736 groups yield 2,228/478/477 images in train/val/test. The draft
assigns 119 of the 412 source test images to train, 16 to validation and
277 to test. Report any subsequent metrics on the project split only.
All train negatives come from one daytime series and all validation
negatives from one nighttime series. Validation is 43.1% negative.
Check the image-quality concern in pair 8 and the preferred views in
pairs 6 and 8. No files were removed. The draft is private and has no
training approval. Do not feed draft CSVs directly to training.

**Earlier negative scene review and split estimates**. All 22 priority decisions
matched the v5 inventory. The reviewer marked 16 groups as the same scene
(139 images), four as different scenes (27 images, no cut points) and two
as uncertain (28 images). The other 370 negatives have no decision in this
review. The two estimates keep each of the two named series in a single
partition. This removes all 31 within-group partition changes across the
22 cases. It separates daytime and nighttime negatives, which may bias
validation. Check the 66 cross-partition image similarity candidates and
the eight flagged quality cases before freezing the data.

The target is 70/15/15. Source test tags cover 412 images or 536 with
matching filename roots. Keeping those families in test already exceeds
477. The private comparison in `D1_Sahne_Kararlari/PLAN.md` covers two
scenarios. Both allocate 536/115/115 images containing potholes and
295/206/63 negatives to train/val/test. Protecting source test families
and retaining the other provisional groups gives 1,928/473/782 images.
Reallocating whole bump-only groups gives 2,228/478/477 but would assign
86 source test images to train and two to validation under those constraints.
Confirm the history of the source partitions first. Neither estimate
authorizes publication, reassignment or training. The v5 files are unchanged.

**Previous private set `Veri_v3`**. The reviewer chose one version for each of
the 73 conflicts. All 5,245 image and label pairs were verified by SHA-256.
There are 744 pothole-only, 3,873 bump-only, 22 mixed and 606 negative images.
The chosen set includes 1,541 images with rectangular labels and 989 with
source correction flags. Training approval and split proposals are unchanged.
Keep v2 to trace both alternatives.

**18 December · Private review set `Veri_v2`**. The replacement pothole ZIP
has 747 pairs and supersedes the incomplete six-pair delivery. Use the private
`OKU.md` and `INCELE.html` together. The review set is outside Git. Keep it
separate from the checkout and transfer only reviewed copies for publication.

- Five archives supplied 5,377 image/label pairs and 25 withdrawn metadata
  records. Of 5,245 distinct images, 59 had identical repeat labels and 73
  had competing labels. Both versions of every conflict remain separate.
- The merged 5,172 images include 744 pothole-only, 3,803 bump-only, 19 mixed
  and 606 negative images. Check 1,538 images with rectangular labels and 937
  with correction flags. No source has an explicit true training approval.
- Candidate groups use filename roots and perceptual similarity. Confirm
  source recordings before adopting a split. The first draft has only 14
  test images with potholes. An optional list of 81 images in 25 groups
  remains unassigned to test pending review. Check the historical Farzad
  holds and review flags in the local notes. No training manifest was issued.

### Intake procedure and earlier snapshot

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
| 18 Dec 2026 | D1 private review set v2 | Reconciled all JPG, TXT and metadata bytes against the five ZIPs. Confirmed 73 conflicts isolated. | Review choices, verify the group split and obtain human approval. |
| 18 Dec 2026 | D1 private review set v3 | Applied 73 of 73 reviewer decisions. Verified original label bytes and preserved v2. | Review quality flags and group boundaries before training approval. |
| 18 Dec 2026 | D1 private candidate v4 | Superseded after clarification of the source exclusion. | Use v5. |
| 18 Dec 2026 | D1 private candidate v5 | Restored 427 images with unchanged labels. Only labels.zip is excluded. | Review coverage and scene groups before training. |
| 18 Dec 2026 | D1 negative scene review | Verified 22 decisions and all 3,183 v5 pairs. Compared two split scenarios privately. | Check source test history and open review items before choosing a split. |
| 18 Dec 2026 | D1 positive scene review | Matched 32 decisions and checked 1,446 candidate pairs in a private grouped draft. | Review the quality flags and validation composition before approval. |
| 18 Dec 2026 | D1 private quality viewer | Verified file hashes, polygon structure and the review JSON round trip in an isolated browser. | Await the reviewer decisions for the 67 priority images. |
| 18 Dec 2026 | D1 first quality decisions | Verified 67 responses, excluded one test image from the candidate list and tested the ten-record follow-up viewer. | Resolve remaining corrections and ambiguous labels before publication. |
| 18 Dec 2026 | D1 private v6 | Applied ten decisions, verified 3,181 pairs and checked the offline comparison. | Assess remaining review coverage and validation bias before training approval. |
| 18 Dec 2026 | D1 flag investigation | Traced 917 flags to saved edit histories and inspected mask previews. | Resolve the six test frames in the private comparison before freezing the evaluation set. |
| 18 Dec 2026 | D1 private v7 | Verified six accepted test corrections and all 3,181 file pairs. | Record training eligibility and validate the approved export before D3. |
| 18 Dec 2026 | D1 closed, D3 proposed | Preserved Veri_v7. Checked all file hashes, current hardware and the single cross-split similarity candidate. Drafted a Colab GPU plan for YOLO26n-seg. | Reconcile review evidence, validate the export and confirm the run before uploading or training. |
| 19 Dec 2026 | D3.1 private audit | Matched 3,181 records to 3,240 source entries. Found 564 source-confirmed negatives and 71 explicit mask decisions. A separate RTX 4050 laptop is the preferred host. | Check CUDA on the ASUS, reconcile 2,546 positive records and the one similarity candidate. Keep 476 test pairs on the Intel machine until model selection is frozen. |
| 19 Dec 2026 | D3.1 accepted release | Group 16 confirmed every saved mask and the distinct scenes. D3 checks passed on 3,181 full and 2,705 transfer records, with one hash-bound review. The M1 validator was unchanged. | Use the private final package for setup. Keep 476 test pairs on Intel. No installation or training was performed on the ASUS. |

For the recording, reserve about three minutes for a real program walkthrough.
Include the user guide, algorithm, actual libraries, executed tests and project
management evidence. Explain one decision from the check sheet or Pareto
analysis. Separate completed activities from planned surveys or votes. If a
member cannot record their required 3–4 minute segment, seek instructor
guidance early. The two-person development plan does not change course rules.
