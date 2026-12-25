"""End-to-end training smoke checks. Set LUKKOTUMBO_DUAL_TEST_BUNDLE to the EXE fixture."""
import copy
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from train_dual_annotations import (
    MixedDataset, MixedModel, RoadPredictor, catalog, common_test, detection_paths, require_version,
)
from ultralytics.cfg import get_cfg
from ultralytics.data.dataset import YOLODataset


@pytest.fixture(scope="module")
def records():
    root = os.environ.get("LUKKOTUMBO_DUAL_TEST_BUNDLE")
    if not root:
        pytest.skip("requires the isolated fixture produced by the portable EXE")
    path = Path(root).resolve()
    assert any(p.startswith("dual-ui-") for p in path.parts)
    require_version()
    return catalog(path)


def test_real_mixed_train_step(records):
    torch.set_num_threads(2)
    torch.manual_seed(3)
    data = MixedDataset(records, "train", size=96, augment=True)
    indices = {entry["source_identity"].split(":")[-1]: i for i, (_, entry) in enumerate(data.examples)}
    assert "box" not in indices and "proposal" not in indices
    model = MixedModel(nc=2, verbose=False)
    model.args = get_cfg()
    model.train()
    opt = torch.optim.SGD(model.parameters(), lr=.001)
    for names, masked in [(("speed", "mixed"), False), (("speed", "polygon"), True)]:
        batch = data.collate([data[indices[name]] for name in names])
        batch["img"] = batch["img"].float()/255
        assert batch["instance_masks"][0][0].numel() == 0
        for image, (rows, masks) in enumerate(batch["instance_masks"]):
            subset = batch["cls"][batch["batch_idx"] == image].flatten()
            assert torch.equal(rows, (subset == 0).nonzero().flatten())
            assert masks.shape[0] == rows.shape[0]
        opt.zero_grad()
        losses, detail = model(batch)
        assert torch.isfinite(losses).all() and losses[0] > 0
        if masked:
            assert losses[1] > 0
        else:
            assert losses[1].item() == 0 and losses[4].item() == 0
        losses.sum().backward()
        assert any(p.grad is not None and p.grad.abs().sum() > 0 for p in model.parameters())
        opt.step()


def test_real_detection_reader(records, tmp_path):
    path = tmp_path / "train.txt"
    rows = detection_paths(records, "train")
    path.write_text("".join(p.as_posix()+"\n" for p in rows), encoding="utf-8")
    dataset = YOLODataset(img_path=str(path), data={"names": {0: "pothole", 1: "speed_bump"}, "nc": 2},
                          imgsz=96, augment=False, task="detect")
    classes = [set(label["cls"].flatten().astype(int)) for label in dataset.labels]
    assert len(classes) == 6 and set.union(*classes) == {0, 1} and classes.count(set()) == 1


def test_shared_test_intersection_reads_only_metadata(records):
    sample = copy.deepcopy(records[0])
    sample.data.update(split="test", model1_image="not-read.jpg", model2_image="not-read.jpg")
    assert common_test([sample]) == [sample.data["source_identity"]]
    with pytest.raises(ValueError, match="only train or val"):
        MixedDataset([sample], "test")


def test_inference_preserves_bump_without_mask():
    holder = SimpleNamespace(model=SimpleNamespace(names={0:"pothole", 1:"speed_bump"}))
    pred = torch.tensor([[2, 2, 10, 10, .8, 1, 1], [3, 3, 12, 12, .9, 0, 1]], dtype=torch.float32)
    result = RoadPredictor.construct_result(holder, pred, torch.zeros((1,3,16,16)),
                                            np.zeros((16,16,3), dtype=np.uint8), "fixture.png", torch.zeros((1,4,4)))
    assert result.boxes.cls.tolist() == [1,0]
    assert list(result.pothole_masks) == [1]


def test_model2_training_snapshot_has_fresh_label_paths(records, tmp_path):
    import hashlib
    from train_dual_annotations import prepare_detection

    validation = copy.deepcopy(next(r for r in records if r.data["source_identity"].endswith(":speed")))
    new_folder = tmp_path / "synthetic-validation"
    new_folder.mkdir()
    new_image = new_folder / "validation.png"
    new_image.write_bytes(validation.file("model2_image").read_bytes() + b"\nsynthetic val")
    (new_folder / "validation.txt").write_bytes(validation.file("model2_label").read_bytes())
    validation.folder = new_folder
    validation.data.update(split="val", model2_image="validation.png", model2_label="validation.txt",
                           source_sha256=hashlib.sha256(new_image.read_bytes()).hexdigest())
    snapshot = tmp_path / "fresh-model2-training"
    config = prepare_detection([*records, validation], snapshot)
    assert config.is_file()
    for split, expected in [("train", 6), ("val", 1)]:
        dataset = YOLODataset(img_path=str(snapshot / "images" / split),
                              data={"names": {0: "pothole", 1: "speed_bump"}, "nc": 2},
                              imgsz=96, augment=False, task="detect")
        assert len(dataset) == expected
        assert all(Path(label["im_file"]).is_relative_to(snapshot) for label in dataset.labels)


def test_letterbox_and_flip_keep_object_and_mask_aligned(records, monkeypatch):
    static = MixedDataset(records, "train", size=96)
    augmented = MixedDataset(records, "train", size=96, augment=True)
    index = next(i for i, (_, e) in enumerate(static.examples) if e["source_identity"].endswith(":polygon"))
    monkeypatch.setattr(torch, "rand", lambda *_: torch.tensor(0.0))
    before, after = static[index], augmented[index]
    assert torch.equal(before["cls"], after["cls"]) and torch.equal(before["mask_rows"], after["mask_rows"])
    assert torch.allclose(1 - before["bboxes"][:, 0], after["bboxes"][:, 0])
    assert torch.allclose(before["bboxes"][:, 1:], after["bboxes"][:, 1:])
    a, b = before["masks"].flip((-1,)).bool(), after["masks"].bool()
    assert (a & b).sum() / (a | b).sum() > .85

