"""Raster-first, single-instance polygon conversion. Never grants human approval."""
import time
import cv2
import numpy as np
from common import polygon_valid

VERSION = 'raster-v2.0'


def rasterize(points, shape):
    h, w = shape
    result = np.zeros(shape, np.uint8)
    if points:
        if not polygon_valid(points):
            raise ValueError('Invalid normalized polygon')
        contour = np.rint(np.asarray(points) * [w, h]).astype(np.int32)
        cv2.fillPoly(result, [contour], 1)
    return result


def convert(mask, shape, min_iou=.995, max_boundary_px=1.5, min_area=9):
    started = time.perf_counter()
    if len(shape)!=2 or min(shape)<=0 or not 0<min_iou<=1 or max_boundary_px<0 or min_area<1:
        raise ValueError('Invalid dimensions or quality thresholds')
    a = np.asarray(mask)
    if a.ndim != 2 or tuple(a.shape) != tuple(shape):
        raise ValueError('Mask/image dimensions mismatch')
    if not np.isfinite(a).all() or not np.isin(a, [0, 1]).all():
        raise ValueError('Binary finite raster required')
    a = a.astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    contours, hierarchy = cv2.findContours(a, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    # Depth parity distinguishes holes from foreground islands.
    holes = 0
    if hierarchy is not None:
        for i in range(len(contours)):
            depth = 0; parent = int(hierarchy[0, i, 3])
            while parent >= 0:
                depth += 1; parent = int(hierarchy[0, parent, 3])
            holes += depth % 2
    reasons = []
    area = int(a.sum())
    if area < min_area: reasons.append('tiny_or_empty_raster')
    if count - 1 != 1: reasons.append('disconnected_or_empty_raster')
    if holes: reasons.append('holes_not_representable_by_single_polygon')
    points = []; epsilon = None; original_vertices = 0
    if not reasons:
        contour = contours[0]
        original_vertices = len(contour)
        # Exact contour first, then ONLY subpixel simplification with measured fidelity.
        for eps in (0., .25, .5):
            candidate = contour if eps == 0 else cv2.approxPolyDP(contour, eps, True)
            candidate = (candidate.reshape(-1, 2) / [shape[1], shape[0]]).tolist()
            if not polygon_valid(candidate): continue
            rendered = rasterize(candidate, shape)
            union = np.logical_or(a, rendered).sum()
            iou = float(np.logical_and(a, rendered).sum() / union) if union else 0.
            if iou >= min_iou:
                points = candidate; epsilon = eps; break
        if not points: reasons.append('no_valid_faithful_single_polygon')
    rendered = rasterize(points, shape)
    union = int(np.logical_or(a, rendered).sum())
    iou = float(np.logical_and(a, rendered).sum()/union) if union else 0.
    boundary = None
    if points:
        kernel = np.ones((3, 3), np.uint8)
        ba = a - cv2.erode(a, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
        bp = rendered - cv2.erode(rendered, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
        da = cv2.distanceTransform(1-ba, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        dp = cv2.distanceTransform(1-bp, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        boundary = float(max(da[bp != 0].max(), dp[ba != 0].max()))
        if boundary > max_boundary_px: reasons.append('boundary_deviation_exceeded')
    metrics = dict(version=VERSION, raster_area=area, polygon_raster_area=int(rendered.sum()),
        polygon_area=(abs(sum(points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1] for i in range(len(points))))*shape[0]*shape[1]/2 if points else 0.),
        vertex_count=len(points), original_vertices=original_vertices, components=count-1,
        component_areas=stats[1:, cv2.CC_STAT_AREA].tolist(), holes=holes,
        iou=iou, boundary_max_px=boundary, geometry_valid=bool(points),
        fidelity_pass=bool(points) and iou>=min_iou and boundary<=max_boundary_px,
        simplification_epsilon_px=epsilon, requires_correction=bool(reasons), reasons=reasons,
        thresholds=dict(min_iou=min_iou,max_boundary_px=max_boundary_px,min_area=min_area),
        conversion_seconds=time.perf_counter()-started, semantic_approval=False, training_approval=False)
    return points, metrics
