# Team annotation and handback

For the team's Windows **1.5.3 Ctrl+S v2** package, use the
[download and save guide](ANNOTATOR_1_5_3.md). In this build an explicit
save can convert an editable box to a rectangular polygon. Check the
object boundary and class before saving. An empty image requires a
visual check before Ctrl+S. The instructions below describe the earlier
source workflow and private batch handback.

## Assign and label

1. The owner gives each teammate an assigned contributor ID, dataset key and
   source version, an independent batch, and a private transfer destination.
   The owner keeps an assignment manifest mapping canonical dataset source,
   stable source image ID, original relative filename and image SHA256 to the
   assigned contributor and similarity family. Record archive SHA256 and original
   source-label SHA256 where present. Keep related image families together and
   preserve existing split and quarantine flags.
2. Use a separate local workspace for each contributor. Place the supplied
   read-only input copy under that workspace's `datasets/raw/`. Verify the
   supplied archive or batch checksum. Keep filenames, paths inside each batch
   and original source labels intact. Use the same input and mapping settings
   when reopening existing work.
3. Choose **Import Dataset** for a folder or **Dataset > Open ZIP / Manifest**
   for a ZIP. Image-only import needs no mapping. For labeled sources, only
   enable editable-source import with the owner's explicit mapping. Class
   **0** is pothole, class **1** is speed_bump. Marked and unmarked bumps belong
   to class 1. Bounding boxes are prompts for polygon annotation. Use the
   left sidebar to select a frame and draw or correct each object.
4. Save Draft or Ctrl+S writes the current revision. Arrows, sidebar navigation,
   **Close Dataset** and regular window closure automatically save edits.
   Wait for **Auto-saved ✓**. On **Save failed**, fix the reported problem and
   use **Retry Save**. Finish or cancel an incomplete drawing before leaving.
   The editor keeps one dataset active. Use **Resume** or the registered dataset
   menu in the same workspace to recover saved progress.
5. The authoritative files are versioned JSON in `annotations/desktop-review/`.
   Complete working pairs appear in `datasets/working/labeled-output/<dataset-id>/`.
   Inspect that location from **Dataset > Open Labeled Output Folder**.
   Drafts and working exports still require human review and separate training
   approval. Preserve annotation, quarantine, source-family and split holds.

## Return a batch

1. Save edits and record any incomplete or rejected items. Create a fresh
   **Export working** snapshot. A completed export contains
   `export-manifest.json` with relative paths, revision numbers, image/label
   hashes and review flags. It is under
   `datasets/working/labeled-output/<dataset-id>/exports/`, or
   `datasets/working/labeled-output/export-bundles/` for multiple sources.
2. Send the manifest and assigned label files, plus the corresponding immutable
   JSON revision chains for changed images. Return incomplete drafts through
   the JSON chains with an explicit incomplete status. Do not copy session files.
   Existing source images can be verified against the owner's copies using the
   manifest. Include image files only when the owner needs them and authorizes
   that private data transfer.
3. Include a batch index with contributor ID, assigned dataset/version, batch ID,
   canonical image IDs, original paths, image/source-label SHA256, Annotator
   source identity, revision/file SHA256, and status. Include the starting
   revision and its hash if the owner gave you a baseline revision. Compute an
   archive SHA256 and send it separately over the agreed private channel.
   There is no need to send data through either code repository.

## Review and reconcile

Extract each delivery into a fresh private intake directory. Verify the archive
and each delivered file's size/hash and keep the original delivery read-only.
Treat manifest paths as relative and reject paths outside the intake directory.
Map every result to the assignment manifest using dataset/version and canonical
source image ID, then match the original relative path and image SHA256 and,
when present, the original source-label hash. Local import IDs can differ across
subsets or settings. Revision numbers and filenames alone are insufficient to
identify a result.

Group results by canonical key. Record identical label and equivalent review
deliveries as duplicates while retaining their provenance. Flag different label
hashes, review metadata, mismatched base revisions, and repeated image hashes
across canonical IDs for manual review. Preserve every candidate and original
source. A reviewer compares geometry, classes, revisions and holds against the
same verified image, documents the resolution, and applies the accepted edits
to a new revision in an isolated owner review workspace. Never overlay revision
trees, import a working export as source data or choose the latest revision
number automatically. Annotator has no automatic team merge or working-export
import. Keep unresolved records out of training. Run split/family and dataset
validation before any training publication.
