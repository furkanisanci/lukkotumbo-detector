"""Persistent offline YOLO + MobileSAM worker for the desktop annotator.

One JSON object per line on stdin and stdout. Library output goes to stderr. The models are
loaded once. Closing stdin (the annotator exiting) ends the worker at once, also during inference.
Results are review-only proposals; nothing here writes or approves labels.
"""
import hashlib
import json
import math
import os
import queue
import re
import sys
import threading
import time

PROTOCOL = 1
SAM_WEIGHTS = 'models/mobile_sam.pt'
CLASSES = {0: 'pothole', 1: 'speed_bump'}


class WorkerError(Exception):
    """An expected failure with a stable code for the desktop application."""
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        while block := handle.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def box_iou(a, b):
    w, h = min(a[2], b[2])-max(a[0], b[0]), min(a[3], b[3])-max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.
    inter = w*h
    return inter/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter)


def checked_box(value, width, height):
    if not isinstance(value, list) or len(value) != 4 or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise WorkerError('bad_request', 'Invalid box')
    box = [min(max(float(v), 0.), float(limit)) for v, limit in zip(value, (width, height, width, height))]
    if box[2]-box[0] < 2 or box[3]-box[1] < 2:
        raise WorkerError('small_box', 'Box outside image or too small')
    return box


def checked_class(value):
    if isinstance(value, bool) or value not in CLASSES:
        raise WorkerError('bad_request', 'Invalid class')
    return int(value)


class Worker:
    def __init__(self):
        from common import ROOT
        self.root = ROOT
        self.sam = self.yolo = None
        self.sam_sha = self.yolo_sha = ''
        self.imgsz = 640
        self.device = '0'

    def weights(self, relative):
        from import_farzad_m21a import local_path
        if not isinstance(relative, str) or not re.fullmatch(r'models/[A-Za-z0-9._-]+\.pt', relative):
            raise WorkerError('bad_request', 'Weights must be models/<name>.pt')
        path = local_path(self.root/relative)
        if not path.is_file():
            raise WorkerError('missing_model', 'Model file not found: '+relative)
        return path

    def load(self, request):
        """Verify SHA256 BEFORE unpickling, then task and class order."""
        from sam_geometry_v3 import VERSION
        self.device = str(request.get('device', '0'))
        model = request.get('model')
        if model is not None:
            path = self.weights(model['weights'])
            expected, actual = str(model['sha256']).lower(), sha256(path)
            if actual != expected:
                raise WorkerError('model_sha256_mismatch', f'Model SHA256 mismatch: expected {expected}, found {actual}')
            imgsz = model['imgsz']
            if isinstance(imgsz, bool) or not isinstance(imgsz, int) or not 32 <= imgsz <= 4096:
                raise WorkerError('bad_request', 'Invalid imgsz')
            if self.yolo is None or self.yolo_sha != actual:
                from common import load_model
                candidate = load_model(path, road=False)
                names = {int(k): v for k, v in candidate.names.items()}
                if candidate.task != 'segment' or names != CLASSES:
                    raise WorkerError('model_rejected', f'Need segment task with {CLASSES}; model has {candidate.task} {names}')
                self.yolo, self.yolo_sha = candidate, actual
            self.imgsz = imgsz
        if self.sam is None:
            path = self.weights(SAM_WEIGHTS)
            self.sam_sha = sha256(path)
            from ultralytics import SAM
            self.sam = SAM(str(path))
        return dict(yolo_sha256=self.yolo_sha if model is not None else '', sam_sha256=self.sam_sha, converter_version=VERSION)

    def image(self, relative):
        from annotator_sam_job import job_path
        if not isinstance(relative, str) or not re.fullmatch(r'\.runtime/annotator-jobs/[a-f0-9]{32}/input\.(jpg|jpeg|png)', relative):
            raise WorkerError('bad_request', 'Image must be the copied input of one annotator job')
        return job_path(relative)

    def segment(self, image, boxes):
        """All boxes of one image in a single SAM call. cls carries the prompt index."""
        result = self.sam.predict(image, bboxes=boxes, device=self.device, verbose=False, retina_masks=True, conf=1e-6)[0]
        found = {}
        if result.masks is not None:
            for k, index in enumerate(result.boxes.cls.tolist()):
                found[int(index)] = result.masks.data[k].detach().cpu().numpy(), float(result.boxes.conf[k])
        return found

    def predict(self, request):
        import cv2
        import numpy as np
        import torch
        from sam_geometry_v3 import convert
        if self.sam is None:
            raise WorkerError('not_loaded', 'Load the models first')
        started = time.perf_counter()
        frame = cv2.imread(str(self.image(request['image'])))
        if frame is None:
            raise WorkerError('unreadable_image', 'Unreadable image')
        height, width = frame.shape[:2]
        if [request.get('width') or width, request.get('height') or height] != [width, height]:
            raise WorkerError('image_size', f'Image is {width}x{height}, record says {request["width"]}x{request["height"]}')
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        def usable(entries):
            # One tiny or outside box must not cost the whole image its proposals.
            for entry in entries:
                try:
                    yield entry, checked_class(entry['class_id']), checked_box(entry['box'], width, height)
                except WorkerError as error:
                    if error.code != 'small_box':
                        raise

        items = [dict(source='existing_box', target=str(b['target']), class_id=cid, box=box)
                 for b, cid, box in usable(request.get('boxes', []))]
        detections = duplicates = 0
        yolo_seconds = sam_seconds = 0.
        if request.get('run_yolo'):
            if self.yolo is None:
                raise WorkerError('not_loaded', 'YOLO model is not loaded')
            limits = {c: float(request['thresholds'][str(c)]) for c in CLASSES}
            if any(not math.isfinite(v) or not 0 < v < 1 for v in limits.values()):
                raise WorkerError('bad_request', 'Invalid thresholds')
            existing = [(cid, box) for _, cid, box in usable(request.get('existing', []))]
            t = time.perf_counter()
            result = self.yolo.predict(frame, conf=min(limits.values()), imgsz=self.imgsz, device=self.device,
                                       verbose=False, retina_masks=True)[0]
            yolo_seconds = time.perf_counter()-t
            for k in range(len(result.boxes)):
                cid, score = int(result.boxes.cls[k]), float(result.boxes.conf[k])
                if cid not in limits or not score > limits[cid]:
                    continue
                detections += 1
                try:
                    box = checked_box([float(v) for v in result.boxes.xyxy[k].tolist()], width, height)
                except WorkerError:
                    continue
                if any(c == cid and box_iou(box, b) >= .5 for c, b in existing):
                    duplicates += 1
                    continue
                points = []
                if result.masks is not None:
                    mask = (result.masks.data[k].detach().cpu().numpy() > 0).astype(np.uint8)
                    points, _ = convert(mask, (height, width), box)
                items.append(dict(source='yolo', target='', class_id=cid, box=box, yolo_polygon=points, yolo_score=score,
                                  threshold=limits[cid]))
        if items:
            boxes = [i['box'] for i in items]
            t = time.perf_counter()
            try:
                found = self.segment(frame, boxes)
            except torch.cuda.OutOfMemoryError:
                # Many prompts on a large image: free the cache and continue in small groups.
                torch.cuda.empty_cache()
                found = {}
                for start in range(0, len(boxes), 4):
                    part = self.segment(frame, boxes[start:start+4])
                    found.update({start+k: v for k, v in part.items()})
            for k, item in enumerate(items):
                item.update(sam_polygon=[], sam_score=None, geometry_metrics=None)
                if k in found:
                    raw, score = found[k]
                    points, metrics = convert(raw, (height, width), item['box'], score)
                    item.update(sam_polygon=points, sam_score=score, geometry_metrics=metrics)
            sam_seconds = time.perf_counter()-t
        for item in items:
            for name in ('yolo_polygon', 'sam_polygon'):
                item[name] = [dict(x=x, y=y) for x, y in item.get(name, [])]
        peak = torch.cuda.max_memory_allocated()/2**20 if torch.cuda.is_available() else 0.
        return dict(width=width, height=height, detections=detections, duplicates=duplicates, proposals=items,
                    seconds=time.perf_counter()-started, yolo_seconds=yolo_seconds, sam_seconds=sam_seconds, gpu_peak_mib=peak)

    def handle(self, request):
        command = request.get('cmd')
        if command == 'load':
            return self.load(request)
        if command == 'predict':
            return self.predict(request)
        if command == 'ping':
            return dict(protocol=PROTOCOL)
        raise WorkerError('bad_request', 'Unknown command')


def failure(error):
    if isinstance(error, WorkerError):
        return error.code
    name = type(error).__name__
    return 'gpu_memory' if name == 'OutOfMemoryError' else 'error:'+name


def reader(stream, lines):
    """EOF means that the annotator is gone; do not finish queued work."""
    for line in stream:
        lines.put(line)
    os._exit(0)


def serve(worker, lines, send):
    while True:
        line = lines.get()
        if not line.strip():
            continue
        number = None
        try:
            request = json.loads(line)
            number = request.get('id')
            if request.get('cmd') == 'shutdown':
                send(dict(id=number, ok=True))
                return
            send(dict(id=number, ok=True, **worker.handle(request)))
        except Exception as error:
            code = failure(error)
            print(f'{code}: {error}', file=sys.stderr, flush=True)
            if code == 'gpu_memory':
                import torch
                torch.cuda.empty_cache()
            send(dict(id=number, ok=False, code=code, message=str(error)[:500]))


def main():
    # Keep a private handle to the real stdout; everything else printed there goes to stderr.
    channel = os.fdopen(os.dup(1), 'w', encoding='utf-8', newline='\n')
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    # Windows: a thread blocked reading the std input pipe deadlocks DLL initialisation (torch, OpenCV),
    # so requests are read from a private handle and the standard one points to the null device.
    requests = os.fdopen(os.dup(0), 'r', encoding='utf-8')
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)

    def scalar(value):
        if hasattr(value, 'tolist'):
            return value.tolist()
        raise TypeError(type(value).__name__)

    def send(message):
        channel.write(json.dumps(message, ensure_ascii=True, allow_nan=False, default=scalar)+'\n')
        channel.flush()

    lines = queue.Queue()
    threading.Thread(target=reader, args=(requests, lines), daemon=True).start()
    send(dict(id=0, ok=True, protocol=PROTOCOL, ready=True))
    serve(Worker(), lines, send)
    channel.flush()
    os._exit(0)


if __name__ == '__main__':
    main()
