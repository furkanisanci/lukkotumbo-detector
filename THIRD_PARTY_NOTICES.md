# Third-party notices and provenance

- Ultralytics code/models: upstream AGPL-3.0 and Enterprise alternatives, https://www.ultralytics.com/license and https://github.com/ultralytics/ultralytics/blob/main/LICENSE. The project owner confirmed applicable Enterprise/distribution permission; no agreement credentials are stored here. YOLO26n-seg release SHA256 matches GitHub's official asset digest.
- MobileSAM upstream: Apache-2.0, https://github.com/ChaoningZhang/MobileSAM/blob/master/LICENSE. The local mobile_sam.pt is the Ultralytics release asset described in configs/model_assets.json; wrapper/distribution terms remain separate. Preserve license/NOTICE when redistributing under the applicable terms.
- Dataset providers: Farzad v1, Final Detections SB_CW_USBv1 v3 and SpeedBumps v7 export metadata declares CC BY 4.0. URLs and exact hashes are in configs/dataset_sources.json. Datasets are NOT distributed by these repositories; manual transfers retain original attribution and change notices.
- Avalonia 12.0.5 / CommunityToolkit.Mvvm 8.4.1: MIT; Inter font package: SIL OFL. NuGet packages are restored, not vendored. Annotator's NOTICE covers its separately confirmed source authority.
- COCO8 smoke images are not distributed. Four historical smoke checkpoints remain local only because their machine-specific pickle metadata is unsuitable for redistribution. No historical args.yaml is used for automatic resume.

Private repository visibility does not itself waive any third-party obligation. No paid service or license purchase was performed during migration.

Local-only checkpoints: four historical COCO8 smoke .pt files remain intact in the original workspace. Only yolo26n-seg.pt and mobile_sam.pt are distributed; configs/model_assets.json records held files and checksums.
