"""Read Annotator dual outputs and train YOLO26 with masks assigned only to potholes."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import torch
import ultralytics
from torch.utils.data import DataLoader, Dataset
from ultralytics import YOLO
from ultralytics.cfg import get_cfg
from ultralytics.models.yolo.segment.predict import SegmentationPredictor
from ultralytics.nn.tasks import SegmentationModel
from ultralytics.engine.results import Results
from ultralytics.utils import ops
from ultralytics.utils.loss import E2ELoss, v8SegmentationLoss

from common import ROOT

VERSION = "8.4.158"


def require_version():
    if ultralytics.__version__ != VERSION:
        raise RuntimeError(f"Mixed road labels require ultralytics=={VERSION}")


def relative(path, root):
    if not path or "\\" in path or ":" in path or any(x in {"", ".", ".."} for x in path.split("/")):
        raise ValueError(f"Invalid bundle path: {path}")
    candidate = (root / path).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError(f"Bundle path escapes root: {path}")
    return candidate


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass
class Record:
    folder: Path
    data: dict

    def file(self, field):
        return relative(self.data[field], self.folder)


def catalog(bundle):
    """Check split and identity across all receipts using metadata only, including the test set."""
    receipts = list(bundle.glob("shared-records/*.json")) + list(bundle.glob("*/shared-records/*.json"))
    rows = {}
    splits = {}
    for receipt in sorted(receipts):
        folder = receipt.parent.parent
        receipt = relative(receipt.relative_to(folder).as_posix(), folder)
        info = json.loads(receipt.read_text(encoding="utf-8"))
        if info.get("state", "complete") != "complete":
            raise ValueError(f"Interrupted projection. Re-export this dataset before training: {receipt.name}")
        identity = info["source_identity"]
        image_hash = info["source_sha256"]
        split = info["split"]
        if not identity or len(image_hash) != 64 or split not in {"train", "val", "test", "unassigned"}:
            raise ValueError(f"Invalid source identity or split in {receipt.name}")
        record = info["record"]
        if (record["dataset_source"] + ":" + record["source_image_id"] != identity
                or record["annotation_version"] != info["revision"]
                or (receipt.stem != hashlib.sha256(identity.encode()).hexdigest())):
            raise ValueError(f"Main revision identity mismatch in {receipt.name}")
        keys = [("bytes", image_hash)]
        if info["family"]:
            keys.append(("family", info["family"]))
        for key in keys:
            if split != "unassigned" and splits.setdefault(key, split) != split:
                raise ValueError(f"Cross-split source or scene family: {key[1]}")
        if identity in rows:
            raise ValueError(f"Duplicate source identity: {identity}")
        rows[identity] = Record(folder, info)
    if not rows:
        raise ValueError(f"No Annotator shared-records found in {bundle}")
    return list(rows.values())


def common_test(records):
    return sorted(r.data["source_identity"] for r in records if
                  r.data["split"] == "test" and r.data["model1_image"] and r.data["model2_image"])


def checked_image(record, model):
    path = record.file(f"model{model}_image")
    if sha(path) != record.data["source_sha256"]:
        raise ValueError(f"Image checksum differs: {path}")
    return path


def validate_targets(entry):
    targets = entry["targets"]
    by_id = {t["instance_id"]: t for t in targets}
    if len(by_id) != len(targets) or any(not i for i in by_id):
        raise ValueError("Missing or duplicate target identity")
    if entry["confirmed_negative"] != (not targets):
        raise ValueError("Empty targets require an explicit negative")
    for target in targets:
        a, b, c, d = target["box"]
        if target["class_id"] not in (0, 1) or not (0 <= a < c <= 1 and 0 <= b < d <= 1):
            raise ValueError("Invalid class or box")
    return by_id


class MixedDataset(Dataset):
    def __init__(self, records, split, size=640, augment=False):
        if split not in {"train", "val"}:
            raise ValueError("Development can read only train or val images")
        if size < 64 or size % 32:
            raise ValueError("Image size must be a multiple of 32 and at least 64")
        self.size, self.augment = size, augment
        self.examples = []
        for record in records:
            data = record.data
            if data["split"] != split or not data["model1_annotation"]:
                continue
            entry = json.loads(record.file("model1_annotation").read_text(encoding="utf-8"))
            if entry != data["entry"] or entry["image_sha256"] != data["source_sha256"]:
                raise ValueError("Mixed projection does not match the main revision")
            by_id = validate_targets(entry)
            pothole_ids = {i for i, target in by_id.items() if target["class_id"] == 0}
            mask_ids = [mask["instance_id"] for mask in entry["masks"]]
            if set(mask_ids) != pothole_ids or len(mask_ids) != len(pothole_ids):
                raise ValueError("Mask targets must correspond exactly to pothole identities")
            self.examples.append((checked_image(record, 1), entry))

    def __len__(self):
        return len(self.examples)

    def __getitem__(self, index):
        file, entry = self.examples[index]
        image = cv2.imdecode(np.fromfile(file, dtype=np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if image is None:
            raise ValueError(f"Unreadable training image {file}")
        height, width = image.shape[:2]
        ratio = min(self.size / width, self.size / height)
        new_w, new_h = round(width * ratio), round(height * ratio)
        x0, y0 = (self.size - new_w) // 2, (self.size - new_h) // 2
        canvas = np.full((self.size, self.size, 3), 114, dtype=np.uint8)
        canvas[y0:y0 + new_h, x0:x0 + new_w] = cv2.resize(image, (new_w, new_h))
        flip = self.augment and bool(torch.rand(()) < .5)
        if flip:
            canvas = canvas[:, ::-1]

        def transform(x, y, hflip):
            x = (x * new_w + x0) / self.size
            return (1 - x if hflip else x, (y * new_h + y0) / self.size)

        index_by_id = {}
        boxes, classes = [], []
        for row, target in enumerate(entry["targets"]):
            a, b, c, d = target["box"]
            a, b = transform(a, b, flip)
            c, d = transform(c, d, flip)
            a, c = sorted((a, c))
            boxes.append([(a + c) / 2, (b + d) / 2, c - a, d - b])
            classes.append(target["class_id"])
            index_by_id[target["instance_id"]] = row
        masks, mask_rows = [], []
        resolution = self.size // 4
        for item in entry["masks"]:
            coords = np.array([transform(p["x"], p["y"], False) for p in item["points"]], dtype=float)
            if len(coords) < 3 or not np.isfinite(coords).all() or (coords < 0).any() or (coords > 1).any():
                raise ValueError("Invalid polygon in mixed projection")
            raster = np.zeros((resolution, resolution), dtype=np.uint8)
            cv2.fillPoly(raster, [np.rint(coords * resolution - .5).astype(np.int32)], 1)
            masks.append(torch.from_numpy(raster[:, ::-1].copy() if flip else raster))
            mask_rows.append(index_by_id[item["instance_id"]])
        return dict(img=torch.from_numpy(canvas[:, :, ::-1].transpose(2, 0, 1).copy()),
                    bboxes=torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                    cls=torch.tensor(classes, dtype=torch.float32).reshape(-1, 1),
                    masks=torch.stack(masks) if masks else torch.empty((0, resolution, resolution), dtype=torch.uint8),
                    mask_rows=torch.tensor(mask_rows, dtype=torch.long))

    @staticmethod
    def collate(examples):
        result = {key: torch.cat([x[key] for x in examples]) for key in ("bboxes", "cls")}
        result["img"] = torch.stack([x["img"] for x in examples])
        result["batch_idx"] = torch.cat([torch.full((len(x["cls"]),), i, dtype=torch.long)
                                         for i, x in enumerate(examples)])
        # Rows are indices within each image, in the same target order used by Ultralytics.
        result["instance_masks"] = [(x["mask_rows"], x["masks"]) for x in examples]
        return result


class PotholeOnlyLoss(v8SegmentationLoss):
    def loss(self, predictions, batch):
        assignment, detection, _ = self.get_assigned_targets_and_loss(predictions, batch)
        foreground, target_rows, target_boxes, _, _ = assignment
        coeff = predictions["mask_coefficient"].permute(0, 2, 1).contiguous()
        proto = predictions["proto"]
        semantic = None
        if isinstance(proto, tuple):
            proto, semantic = proto
        mask_loss = (proto * 0).sum() + (coeff * 0).sum()
        semantic_loss = (semantic * 0).sum() if semantic is not None else proto.new_zeros(())
        count = 0
        image_hw = torch.tensor(predictions["feats"][0].shape[2:], device=proto.device) * self.stride[0]
        for image, (rows, masks) in enumerate(batch["instance_masks"]):
            if rows.numel() == 0:
                continue
            rows = rows.to(proto.device)
            match = (target_rows[image, :, None] == rows[None, :]) & foreground[image, :, None]
            anchors, mask_indices = match.nonzero(as_tuple=True)
            if anchors.numel() == 0:
                continue
            _, h, w = masks.shape
            basis = proto[image]
            if basis.shape[-2:] != (h, w):
                basis = torch.nn.functional.interpolate(basis[None], (h, w), mode="bilinear", align_corners=False)[0]
            bounds = target_boxes[image, anchors] / image_hw[[1, 0, 1, 0]]
            area = (bounds[:, 2:] - bounds[:, :2]).prod(dim=1).clamp_min(1e-9)
            bounds = bounds * bounds.new_tensor([w, h, w, h])
            mask_loss = mask_loss + self.single_mask_loss(masks.to(proto.device).float()[mask_indices],
                                                         coeff[image, anchors], basis, bounds, area)
            count += anchors.numel()
        segmentation = mask_loss * self.hyp.box / max(count, 1)
        values = torch.stack((detection[0], segmentation, detection[1], detection[2], semantic_loss))
        return values * proto.shape[0], dict(zip(self.loss_names, values.detach()))


class MixedModel(SegmentationModel):
    def init_criterion(self):
        if getattr(self.model[-1], "one2one_cv2", None) is not None:
            return E2ELoss(self, PotholeOnlyLoss)
        return PotholeOnlyLoss(self)


class RoadPredictor(SegmentationPredictor):
    def construct_result(self, pred, img, orig_img, img_path, proto):
        boxes = pred[:, :6].clone()
        boxes[:, :4] = ops.scale_boxes(img.shape[2:], boxes[:, :4], orig_img.shape)
        potholes = (pred[:, 5] == 0).nonzero(as_tuple=True)[0]
        result = Results(orig_img, path=img_path, names=self.model.names, boxes=boxes)
        result.pothole_masks = {}
        if len(potholes):
            masks = ops.process_mask_native(proto, pred[potholes, 6:], boxes[potholes, :4], orig_img.shape[:2])
            result.pothole_masks = dict(zip(potholes.tolist(), masks))
        return result


def predict(model, source, **kwargs):
    """Return images with per-object boxes, adding a mask only for class 0."""
    for result in model.predict(source, predictor=RoadPredictor, stream=True, **kwargs):
        yield [{"class_id": int(box.cls.item()), "box": box.xyxy[0], "score": float(box.conf.item()),
                **({"mask": result.pothole_masks[index]} if index in result.pothole_masks else {})}
               for index, box in enumerate(result.boxes)]


def detection_paths(records, split):
    if split not in {"train", "val"}:
        raise ValueError("Development can read only train or val images")
    paths = []
    for record in records:
        data = record.data
        if data["split"] != split or not data["model2_image"]:
            continue
        entry = data["entry"]
        validate_targets(entry)
        expected = []
        for target in entry["targets"]:
            a, b, c, d = target["box"]
            expected.append([target["class_id"], (a+c)/2, (b+d)/2, c-a, d-b])
        label = record.file("model2_label")
        rows = [line.split() for line in label.read_text(encoding="utf-8").splitlines()]
        actual = np.array(rows, dtype=np.float64).reshape(-1, 5)
        if actual.shape != (len(expected), 5) or not np.allclose(actual, np.asarray(expected).reshape(-1, 5), atol=1e-9, rtol=0):
            raise ValueError(f"Detection projection differs from the main revision: {label}")
        paths.append(checked_image(record, 2))
    return paths


def prepare_detection(records, destination):
    import shutil
    import yaml

    paths = {split: detection_paths(records, split) for split in ("train", "val")}
    if any(not images for images in paths.values()):
        raise ValueError("Model 2 needs both train and val samples")
    destination.mkdir(parents=True, exist_ok=False)
    by_image = {record.file("model2_image"): record for record in records if record.data["model2_image"]}
    config = {"path": str(destination.resolve()), "names": {0: "pothole", 1: "speed_bump"}}
    # Each prepared snapshot gets fresh paths, including the YOLO label cache path.
    for split, images in paths.items():
        image_dir = destination / "images" / split
        label_dir = destination / "labels" / split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        for image in images:
            record = by_image[image]
            copied_image = image_dir / image.name
            copied_label = label_dir / (image.stem + ".txt")
            shutil.copyfile(image, copied_image)
            shutil.copyfile(record.file("model2_label"), copied_label)
            snapshot = Record(destination, {**record.data, "model2_image": copied_image.relative_to(destination).as_posix(),
                                            "model2_label": copied_label.relative_to(destination).as_posix()})
            detection_paths([snapshot], split)
        config[split] = (Path("images") / split).as_posix()
    output = destination / "data.yaml"
    output.write_text(yaml.safe_dump(config), encoding="utf-8")
    return output


def train_mixed(records, output, weights, size, batch, epochs, device):
    model = MixedModel(nc=2, verbose=False)
    if weights:
        model.load(YOLO(str(weights)).model)
    model.names = {0: "pothole", 1: "speed_bump"}
    model.args = get_cfg(overrides={"epochs": epochs})
    model.to(device).train()
    loader = DataLoader(MixedDataset(records, "train", size, augment=True), batch_size=batch,
                        shuffle=True, collate_fn=MixedDataset.collate)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001)
    for _ in range(epochs):
        for sample in loader:
            for key in ("img", "cls", "bboxes", "batch_idx"):
                sample[key] = sample[key].to(device)
            sample["img"] = sample["img"].float() / 255
            optimizer.zero_grad(set_to_none=True)
            vector, _ = model(sample)
            vector.sum().backward()
            optimizer.step()
        if hasattr(model.criterion, "update"):
            model.criterion.update()
    with output.open("xb") as stream:
        torch.save(model.state_dict(), stream)


def load_mixed_predictor(weights):
    require_version()
    yolo = YOLO("yolo26n-seg.yaml")
    yolo.model = MixedModel(nc=2, verbose=False)
    yolo.model.names = {0: "pothole", 1: "speed_bump"}
    yolo.model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return yolo


def main():
    require_version()
    cli = argparse.ArgumentParser()
    cli.add_argument("command", choices=("report", "prepare-detection", "train-mixed"))
    cli.add_argument("bundle", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--weights", type=Path)
    cli.add_argument("--epochs", type=int, default=1)
    cli.add_argument("--size", type=int, default=640)
    cli.add_argument("--batch", type=int, default=4)
    cli.add_argument("--device", default="cpu")
    args = cli.parse_args()
    def project(path):
        path = path.resolve()
        if not path.is_relative_to(ROOT):
            cli.error("Use Detector-local paths")
        return path
    rows = catalog(project(args.bundle))
    if args.command == "report":
        print(json.dumps({"common_test_identities": common_test(rows)}, ensure_ascii=False))
    elif args.output is None:
        cli.error("--output is required")
    elif args.command == "prepare-detection":
        print(prepare_detection(rows, project(args.output)))
    else:
        if min(args.epochs, args.batch) < 1:
            cli.error("--epochs and --batch must be positive")
        train_mixed(rows, project(args.output), project(args.weights) if args.weights else None,
                    args.size, args.batch, args.epochs, args.device)


if __name__ == "__main__":
    main()
