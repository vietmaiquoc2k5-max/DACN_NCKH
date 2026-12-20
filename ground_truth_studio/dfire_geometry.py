"""Read-only geometry proposals for human review of boundary violations."""
from fractions import Fraction
import math

import cv2

from ground_truth_studio.dfire_rounding import serialize_review_boxes

GEOMETRY = "MANUAL_GEOMETRY"
EDGE_NAMES = ("left", "top", "right", "bottom")
KEYS = ("x", "y", "w", "h")


def _axis(left, right):
    center = float((left + right) / 2)
    limit = 2 * min(Fraction(center), 1 - Fraction(center))
    extent = float(min(right - left, limit))
    if Fraction(extent) > limit:
        extent = math.nextafter(extent, 0.0)
    if extent <= 0:
        raise ValueError("Clipped box cannot be represented with positive area.")
    return center, extent


def clip_proposals(original, width, height):
    """Intersect source rectangles exactly, then encode valid binary64 editor coordinates.

    Metrics use the geometric intersection. A fully outside rectangle blocks
    the image-level proposal so the editor cannot silently drop an object.
    """
    if width <= 0 or height <= 0 or not 0 < len(original) <= 500:
        raise ValueError("Invalid source image or box count.")
    candidate, measurements = [], []
    pixel_scale = (width, height, width, height)
    for number, box in enumerate(original, 1):
        category = box["class_id"]
        x, y, w, h = (Fraction(str(box[key])) for key in KEYS)
        if type(category) is not int or category not in (0, 1) or min(w, h) <= 0:
            raise ValueError("Invalid source class or box area.")
        edges = (x-w/2, y-h/2, x+w/2, y+h/2)
        overflow = tuple(max(Fraction(), v) for v in (-edges[0], -edges[1], edges[2]-1, edges[3]-1))
        intersection = (max(0, edges[0]), max(0, edges[1]), min(1, edges[2]), min(1, edges[3]))
        left, top, right, bottom = intersection
        area = max(0, right-left) * max(0, bottom-top)
        proposed = None
        if area > 0:
            try:
                cx, bw = _axis(left, right)
                cy, bh = _axis(top, bottom)
                proposed = {"class_id": category, "x": cx, "y": cy, "w": bw, "h": bh}
                serialize_review_boxes([proposed])
            except ValueError:
                proposed = None
        candidate.append(proposed)
        measurements.append({
            "bbox_index": number, "class_id": category,
            "source_xyxy_px": tuple(float(v*n) for v,n in zip(edges, pixel_scale)),
            "outside_edges": tuple(name for name,v in zip(EDGE_NAMES, overflow) if v),
            "overrun_px": tuple(float(v*n) for v,n in zip(overflow, pixel_scale)),
            "overrun_fraction": tuple(map(float, overflow)),
            "intersection_xyxy_px": tuple(float(v*n) for v,n in zip(intersection, pixel_scale)) if area else None,
            "source_area_px2": float(w*h*width*height), "intersection_area_px2": float(area*width*height),
            "intersection_iou": float(area/(w*h)), "area_loss_fraction": float(1-area/(w*h)),
            "proposal_xywh": tuple(proposed[k] for k in KEYS) if proposed else None,
        })
    return measurements, candidate if all(box is not None for box in candidate) else None


def mark_outside_edges(pixels, measurements):
    """Mark the image boundary next to each visible out-of-bounds rectangle."""
    view = pixels.copy()
    height, width = view.shape[:2]
    for row in measurements:
        intersection = row["intersection_xyxy_px"]
        if intersection is None:
            continue
        left, top, right, bottom = (round(v) for v in intersection)
        segments = {
            "left": ((0, top), (0, bottom)),
            "top": ((left, 0), (right, 0)),
            "right": ((width - 1, top), (width - 1, bottom)),
            "bottom": ((left, height - 1), (right, height - 1)),
        }
        for side in row["outside_edges"]:
            start, end = segments[side]
            cv2.line(view, start, end, (0, 0, 255), 5)
    return view
