"""Local bounded SAM inference: same files and return values as v2, tolerant v3 polygon conversion."""
import time
import hashlib
import numpy as np
import cv2
from common import write_json
from sam_geometry_v3 import convert
from sam_raster_job_v2 import save_png


def infer(model, image, box, folder, device='0'):
    frame = cv2.imread(str(image))
    if frame is None: raise ValueError('Image loading failed')
    started = time.perf_counter()
    # conf near zero: a low-scoring mask is kept and flagged for review instead of being dropped.
    result = model.predict(str(image), bboxes=[box], device=device, verbose=False, retina_masks=True, conf=1e-6)[0]
    duration = time.perf_counter()-started
    if result.masks is None or len(result.masks.data)!=1:
        raise ValueError('Expected exactly one raster mask')
    score = float(result.boxes.conf[0])
    raw = result.masks.data[0].detach().cpu().numpy()
    # Preserve exact returned array BEFORE dimension/binary conversion validation.
    with (folder/'raw-model-mask.npy').open('xb') as f: np.save(f, raw, allow_pickle=False)
    legacy = result.masks.xyn[0].tolist()
    write_json(folder/'legacy-contour.json', {'polygon':legacy})
    points, metrics = convert(raw, frame.shape[:2], box, score)
    save_png(folder/'raw-mask.png', (raw*255).astype(np.uint8))
    rgba=np.zeros((*raw.shape,4),np.uint8);rgba[raw!=0]=[255,0,255,130]
    save_png(folder/'raw-overlay.png',rgba)
    metrics.update(inference_seconds=duration,raw_dtype=str(raw.dtype),raw_shape=list(raw.shape),
        raw_sha256=hashlib.sha256((folder/'raw-model-mask.npy').read_bytes()).hexdigest())
    write_json(folder/'polygon.json',{'polygon':points,'metrics':metrics})
    return points,metrics,raw,legacy
