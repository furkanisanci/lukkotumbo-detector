import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import annotator_model_worker as w

H, W = 64, 96


class FakeYolo:
    task, names = 'segment', {0: 'pothole', 1: 'speed_bump'}

    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def predict(self, frame, **kw):
        self.calls.append(kw)
        rows = [r for r in self.rows if r[1] > kw['conf']]
        masks = torch.zeros((len(rows), H, W))
        for k, (_, _, b) in enumerate(rows):
            masks[k, b[1]:b[3], b[0]:b[2]] = 1
        return [SimpleNamespace(masks=SimpleNamespace(data=masks) if rows else None, boxes=Boxes(rows))]


class Boxes:
    def __init__(self, rows):
        self.cls = torch.tensor([float(r[0]) for r in rows])
        self.conf = torch.tensor([r[1] for r in rows])
        self.xyxy = torch.tensor([[float(v) for v in r[2]] for r in rows]).reshape(-1, 4)

    def __len__(self):
        return len(self.cls)


class FakeSam:
    """Returns masks in reverse order and may drop one prompt, so index mapping is really tested."""
    def __init__(self, drop=(), oom=0):
        self.drop, self.oom, self.calls = drop, oom, []

    def predict(self, frame, bboxes, **kw):
        self.calls.append((bboxes, kw))
        if len(bboxes) > 4 and self.oom:
            raise torch.cuda.OutOfMemoryError('synthetic')
        rows = []
        for k, b in reversed(list(enumerate(bboxes))):
            if k not in self.drop:
                m = torch.zeros((H, W))
                m[int(b[1]):int(b[3]), int(b[0]):int(b[2])] = 1
                rows.append((k, .9-k/100, m))
        if not rows:
            return [SimpleNamespace(masks=None, boxes=None)]
        return [SimpleNamespace(masks=SimpleNamespace(data=torch.stack([r[2] for r in rows])),
                                boxes=SimpleNamespace(cls=torch.tensor([r[0] for r in rows]), conf=torch.tensor([r[1] for r in rows])))]


@pytest.fixture
def job():
    folder = ROOT/'.runtime/annotator-jobs'/uuid.uuid4().hex
    folder.mkdir(parents=True)
    cv2.imwrite(str(folder/'input.png'), np.zeros((H, W, 3), np.uint8))
    yield (folder/'input.png').relative_to(ROOT).as_posix()
    (folder/'input.png').unlink()
    folder.rmdir()


def worker(rows=(), **sam):
    x = w.Worker()
    x.yolo, x.sam = FakeYolo(list(rows)), FakeSam(**sam)
    return x


def ask(x, job, **kw):
    return x.predict(dict(image=job, width=W, height=H, thresholds={'0': .15, '1': .25}, **kw))


def test_boxes_and_yolo_share_one_sam_call_and_keep_their_own_mask(job):
    x = worker([(0, .5, [50, 10, 80, 30]), (1, .6, [5, 40, 60, 60])])
    out = ask(x, job, run_yolo=True, boxes=[dict(target='box-1', class_id=1, box=[10, 5, 40, 30])])
    assert len(x.sam.calls) == 1 and x.sam.calls[0][1]['conf'] == 1e-6
    assert [p['source'] for p in out['proposals']] == ['existing_box', 'yolo', 'yolo']
    for p in out['proposals']:
        xs, ys = [q['x']*W for q in p['sam_polygon']], [q['y']*H for q in p['sam_polygon']]
        assert np.allclose([min(xs), min(ys), max(xs), max(ys)], p['box'], atol=1.5)
    first = out['proposals'][0]
    assert first['target'] == 'box-1' and first['yolo_polygon'] == [] and first['sam_score'] == pytest.approx(.9)
    assert out['proposals'][1]['yolo_polygon'] and out['proposals'][1]['geometry_metrics']['version'] == 'raster-v3.0'


def test_class_thresholds_are_strict_and_yolo_runs_with_the_lower(job):
    x = worker([(0, .15000001, [1, 1, 20, 20]), (0, .16, [30, 1, 50, 20]), (1, .25, [1, 30, 20, 50]), (1, .2, [60, 1, 80, 20]), (1, .26, [30, 30, 60, 50])])
    x.yolo.rows[0] = (0, .15, [1, 1, 20, 20])
    out = ask(x, job, run_yolo=True)
    assert x.yolo.calls[0]['conf'] == .15
    kept = [(p['class_id'], round(p['yolo_score'], 2), p['threshold']) for p in out['proposals']]
    assert (0, .16, .15) in kept and (1, .26, .25) in kept and all(s != .2 for _, s, _ in kept)
    assert all(p['yolo_score'] > p['threshold'] for p in out['proposals'])


def test_duplicate_of_same_class_object_is_skipped_but_other_class_is_kept(job):
    x = worker([(0, .5, [10, 10, 40, 40]), (1, .5, [50, 10, 80, 40])])
    existing = [dict(class_id=0, box=[12, 10, 40, 40]), dict(class_id=0, box=[50, 10, 80, 40])]
    out = ask(x, job, run_yolo=True, existing=existing)
    assert out['detections'] == 2 and out['duplicates'] == 1 and [p['class_id'] for p in out['proposals']] == [1]
    assert w.box_iou([0, 0, 10, 10], [5, 0, 15, 10]) == pytest.approx(1/3) and w.box_iou([0, 0, 1, 1], [2, 2, 3, 3]) == 0


def test_yolo_polygon_survives_when_sam_gives_nothing(job):
    out = ask(worker([(0, .5, [10, 10, 40, 40])], drop=(0,)), job, run_yolo=True)
    assert out['proposals'][0]['sam_polygon'] == [] and len(out['proposals'][0]['yolo_polygon']) >= 3


def test_gpu_memory_error_falls_back_to_small_groups(job):
    x = worker(oom=1)
    boxes = [dict(target=str(k), class_id=0, box=[k*8, 5, k*8+7, 30]) for k in range(10)]
    out = ask(x, job, boxes=boxes)
    assert [len(c[0]) for c in x.sam.calls] == [10, 4, 4, 2]
    for p in out['proposals']:
        assert min(q['x']*W for q in p['sam_polygon']) == pytest.approx(int(p['target'])*8, abs=1.5)


def test_no_boxes_without_yolo_gives_no_proposal_and_no_sam_call(job):
    x = worker()
    assert ask(x, job)['proposals'] == [] and not x.sam.calls


@pytest.mark.parametrize('image', ['../x.png', 'C:/x.png', 'datasets/raw/a.jpg', '.runtime/annotator-jobs/'+'a'*32+'/other.png', '.runtime/annotator-jobs/'+'a'*32+'/../input.png'])
def test_only_copied_job_input_is_read(image):
    with pytest.raises((w.WorkerError, ValueError)):
        ask(worker(), image)


@pytest.mark.parametrize('box', [[0, 0, float('nan'), 5], [1, 2, 3], [True, 1, 20, 20], 'x'])
def test_bad_boxes_rejected(job, box):
    with pytest.raises(w.WorkerError):
        ask(worker(), job, boxes=[dict(target='b', class_id=0, box=box)])


def test_tiny_or_outside_box_is_skipped_without_losing_the_image(job):
    small = [dict(target='s', class_id=0, box=[0, 0, 1, 30]), dict(target='o', class_id=0, box=[200, 5, 300, 20])]
    out = ask(worker([(0, .5, [50, 10, 80, 30])]), job, run_yolo=True, existing=small, boxes=small+[dict(target='good', class_id=1, box=[5, 5, 30, 30])])
    assert [p['target'] for p in out['proposals']] == ['good', '']


def test_image_size_mismatch_rejected(job):
    with pytest.raises(w.WorkerError) as e:
        worker().predict(dict(image=job, width=W+1, height=H))
    assert e.value.code == 'image_size'


@pytest.mark.parametrize('weights', ['../x.pt', 'models/../a.pt', 'C:/a.pt', 'datasets/a.pt', 'models/a.txt'])
def test_weights_path_is_confined(weights):
    with pytest.raises(w.WorkerError):
        w.Worker().weights(weights)


def test_wrong_sha256_is_rejected_before_loading(monkeypatch):
    import common
    monkeypatch.setattr(common, 'load_model', lambda *a, **k: pytest.fail('model was opened'))
    with pytest.raises(w.WorkerError) as e:
        w.Worker().load(dict(model=dict(weights='models/yolo26n-seg.pt', sha256='0'*64, imgsz=640)))
    assert e.value.code == 'model_sha256_mismatch'


@pytest.mark.parametrize('task,names', [('detect', {0: 'pothole', 1: 'speed_bump'}), ('segment', {0: 'speed_bump', 1: 'pothole'}), ('segment', {0: 'pothole'})])
def test_wrong_task_or_class_order_is_rejected(monkeypatch, task, names):
    import common
    path = ROOT/'models/yolo26n-seg.pt'
    monkeypatch.setattr(common, 'load_model', lambda *a, **k: SimpleNamespace(task=task, names=names))
    x = w.Worker()
    with pytest.raises(w.WorkerError) as e:
        x.load(dict(model=dict(weights='models/yolo26n-seg.pt', sha256=hashlib.sha256(path.read_bytes()).hexdigest(), imgsz=640)))
    assert e.value.code == 'model_rejected' and x.yolo is None


def start():
    return subprocess.Popen([sys.executable, '-B', 'scripts/annotator_model_worker.py'], cwd=ROOT, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')


def test_protocol_stays_clean_and_errors_do_not_end_the_worker():
    p = start()
    try:
        lines = ['{"id":1,"cmd":"ping"}', 'not json', '{"id":2,"cmd":"unknown"}', '{"id":3,"cmd":"predict","image":"x"}', '{"id":4,"cmd":"shutdown"}']
        p.stdin.write('\n'.join(lines)+'\n')
        p.stdin.flush()
        replies = [json.loads(p.stdout.readline()) for _ in range(6)]
        assert p.wait(timeout=20) == 0 and p.stdout.read() == ''
    finally:
        p.kill()
        for stream in (p.stdin, p.stdout, p.stderr):
            stream.close()
    assert replies[0]['ready'] and [r['id'] for r in replies] == [0, 1, None, 2, 3, 4]
    assert [r['ok'] for r in replies] == [True, True, False, False, False, True] and replies[4]['code'] == 'not_loaded'


def test_worker_exits_when_stdin_closes():
    p = start()
    assert json.loads(p.stdout.readline())['ready']
    p.stdin.close()
    assert p.wait(timeout=20) == 0
    p.stdout.close()
    p.stderr.close()
