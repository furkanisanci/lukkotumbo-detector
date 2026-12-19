"""SAM maskesini tek, temiz poligona cevirir. Insan onayi vermez."""
import cv2
import numpy as np

from common import polygon_valid
from sam_geometry_v2 import convert as convert_v2
from sam_geometry_v2 import rasterize

VERSION = 'raster-v3.0'


def main_region(mask, box, margin=.10, kernel=3):
    """Kutuya kirp, puruzu al, en buyuk parcayi sec, deliklerini doldur."""
    h, w = mask.shape
    x1, y1, x2, y2 = box
    mx, my = (x2 - x1) * margin, (y2 - y1) * margin
    a = np.zeros_like(mask)
    ys = slice(max(0, int(y1 - my)), min(h, int(np.ceil(y2 + my))))
    xs = slice(max(0, int(x1 - mx)), min(w, int(np.ceil(x2 + mx))))
    a[ys, xs] = mask[ys, xs]
    if kernel > 1:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel))
        opened = cv2.morphologyEx(cv2.morphologyEx(a, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)
        a = opened if opened.any() else a
    contours, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, a
    contour = max(contours, key=cv2.contourArea)
    region = np.zeros_like(mask)
    cv2.drawContours(region, [contour], -1, 1, cv2.FILLED)
    return contour, region


def convert(mask, shape, box, score=None, min_area=9):
    points, metrics = convert_v2(mask, shape)  # Girdi denetimi ve ham olcumler ayni kalir.
    raw = np.asarray(mask).astype(np.uint8)
    h, w = shape
    points, epsilon, region = [], None, np.zeros_like(raw)
    for kernel in (3, 5, 7, 9):
        contour, region = main_region(raw, box, kernel=kernel)
        if contour is None or region.sum() < min_area:
            continue
        for eps in (.75, 1., 1.5, 2.):
            candidate = (cv2.approxPolyDP(contour, eps, True).reshape(-1, 2) / [w, h]).tolist()
            if polygon_valid(candidate):
                points, epsilon = candidate, eps
                break
        if points:
            break
    rendered = rasterize(points, shape)
    union = int(np.logical_or(raw, rendered).sum())
    iou = float(np.logical_and(raw, rendered).sum() / union) if union else 0.
    reasons = []
    if not points:
        reasons.append('no_valid_polygon')
    elif iou < .85:
        reasons.append('polygon_differs_from_raw_mask')
    if score is not None and score < .6:
        reasons.append('low_sam_score')
    metrics.update(version=VERSION, vertex_count=len(points), polygon_raster_area=int(rendered.sum()), iou=iou,
                   boundary_max_px=None, geometry_valid=bool(points), fidelity_pass=bool(points) and iou >= .85,
                   simplification_epsilon_px=epsilon, sam_score=score, requires_correction=bool(reasons),
                   reasons=reasons, raw_reasons=metrics['reasons'],
                   thresholds=dict(min_iou=.85, min_score=.6, min_area=min_area, box_margin=.10))
    metrics['polygon_area'] = float(cv2.contourArea(np.float32(points) * np.float32([w, h]))) if points else 0.
    return points, metrics
