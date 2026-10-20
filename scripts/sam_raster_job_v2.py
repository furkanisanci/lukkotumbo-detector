"""Local bounded SAM inference preserving exact model raster and legacy contours."""
import time
import hashlib
import numpy as np
import cv2
from common import ROOT, write_json
from sam_geometry_v2 import convert


def save_png(path, array):
    ok, data = cv2.imencode('.png', array)
    if not ok: raise ValueError('PNG encoding failed')
    with path.open('xb') as f: f.write(data.tobytes())


def infer(model, image, box, folder, device='0'):
    frame = cv2.imread(str(image))
    if frame is None: raise ValueError('Image loading failed')
    started = time.perf_counter()
    result = model.predict(str(image), bboxes=[box], device=device, verbose=False, retina_masks=True)[0]
    duration = time.perf_counter()-started
    if result.masks is None or len(result.masks.data)!=1:
        raise ValueError('Expected exactly one raster mask')
    raw = result.masks.data[0].detach().cpu().numpy()
    # Preserve exact returned array BEFORE dimension/binary conversion validation.
    with (folder/'raw-model-mask.npy').open('xb') as f: np.save(f, raw, allow_pickle=False)
    legacy = result.masks.xyn[0].tolist()
    write_json(folder/'legacy-contour.json', {'polygon':legacy})
    points, metrics = convert(raw, frame.shape[:2])
    save_png(folder/'raw-mask.png', (raw*255).astype(np.uint8))
    rgba=np.zeros((*raw.shape,4),np.uint8);rgba[raw!=0]=[255,0,255,130]
    save_png(folder/'raw-overlay.png',rgba)
    metrics.update(inference_seconds=duration,raw_dtype=str(raw.dtype),raw_shape=list(raw.shape),
        raw_sha256=hashlib.sha256((folder/'raw-model-mask.npy').read_bytes()).hexdigest())
    write_json(folder/'polygon.json',{'polygon':points,'metrics':metrics})
    return points,metrics,raw,legacy
