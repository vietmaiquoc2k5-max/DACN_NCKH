"""Propose boundary corrections consistent with the precision of the YOLO source."""
import math
import re
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter

from scripts.week6.controlled_remediation_v9 import label_counts


DECIMAL_COORDINATE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
COORDINATES = ("x", "y", "w", "h")
EQUIVALENT = {"EXACT_MATCH", "NUMERIC_REPRESENTATION_ONLY", "ORDER_ONLY", "TECHNICALLY_EQUIVALENT_GEOMETRY"}
# V9.1 box_plan snaps the clipped edges inward on a 10**8 grid.
LEGACY_EDGE_GRID = Fraction(1, 10**8)


def serialize_review_boxes(boxes):
    """Encode the reviewed binary64 values without snapping or clipping."""
    if not boxes:
        raise ValueError("Không thể xác nhận ảnh Fire/Smoke với danh sách box rỗng.")
    lines = []
    for box in boxes:
        category = box["class_id"]
        values = [box[key] for key in COORDINATES]
        if type(category) is not int or category not in (0, 1) or any(
            type(value) not in (int, float) or not math.isfinite(value) for value in values
        ):
            raise ValueError("Class hoặc tọa độ box không hợp lệ.")
        tokens = [str(value) for value in values]
        line = " ".join([str(category), *tokens])
        try:
            label_counts(line.encode("ascii"))
        except ValueError:
            # A shortest decimal can straddle an edge even when the exact
            # stored binary64 values do not. Try their exact representation.
            tokens = [format(Decimal(value), "f") for value in values]
            line = " ".join([str(category), *tokens])
            label_counts(line.encode("ascii"))
        if list(map(float, tokens)) != values:
            raise ValueError("Không thể tuần tự hóa bbox mà giữ nguyên tọa độ.")
        lines.append(line)
    return ("\n".join(lines) + "\n").encode("ascii")


def bbox_statistics(boxes, width, height):
    """Count each supplied overlay independently and measure all four edges."""
    def overrun_for(x, y, w, h):
        return max(0, (w / 2 - x) * width, (x + w / 2 - 1) * width,
                   (h / 2 - y) * height, (y + h / 2 - 1) * height)

    counts = Counter()
    violations = 0
    max_overrun = Fraction()
    for box in boxes:
        category = box.get("class_id")
        valid_class = type(category) is int and category in (0, 1)
        if valid_class:
            counts[category] += 1
        try:
            x, y, w, h = (Fraction(str(box[key])) for key in COORDINATES)
        except (KeyError, ValueError, ZeroDivisionError):
            violations += 1
            continue
        overrun = overrun_for(x, y, w, h)
        if overrun and all(type(box[key]) in (int, float) for key in COORDINATES):
            # Use the same in-bounds interpretation as the lossless serializer.
            if not overrun_for(*(Fraction(box[key]) for key in COORDINATES)):
                overrun = Fraction()
        max_overrun = max(max_overrun, overrun)
        if not valid_class or not (0 < w <= 1 and 0 < h <= 1) or overrun:
            violations += 1
    return {"smoke": counts[0], "fire": counts[1], "total": len(boxes),
            "violations": violations, "max_overrun_px": float(max_overrun)}


def _edges(box):
    x, y, w, h = (Fraction(box[key]) for key in COORDINATES)
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def _edge_error(box):
    x, y, w, h = (Fraction(math.ulp(box[k])) for k in COORDINATES)
    return x + w / 2, y + h / 2


def _valid_boxes(boxes):
    if not isinstance(boxes, list) or not 0 < len(boxes) <= 500:
        return False
    for box in boxes:
        if (not isinstance(box, dict) or set(box) != {"class_id", *COORDINATES}
                or type(box["class_id"]) is not int or box["class_id"] not in (0, 1)
                or any(type(box[key]) not in (int, float) or not 0 <= box[key] <= 1 for key in COORDINATES)
                or not box["w"] or not box["h"]):
            return False
        left, top, right, bottom = _edges(box)
        ex, ey = _edge_error(box)
        if not (left >= -ex and top >= -ey and right <= 1 + ex and bottom <= 1 + ey):
            return False
    return True


def _same_number(a, b):
    # The distance between two roundings of the same value is bounded
    # by one neighboring binary64 value. This cannot bridge a decimal-grid move.
    return a == b or math.nextafter(a, b) == b


def _numeric_match(left, right):
    return left["class_id"] == right["class_id"] and _same_geometry(left, right)


def _same_geometry(left, right):
    return all(_same_number(left[k], right[k]) for k in COORDINATES)


def _legacy_match(current, legacy, dimensions, shift):
    if current["class_id"] != legacy["class_id"]:
        return False
    new_edges, old_edges = _edges(current), _edges(legacy)
    ex, ey = (a + b for a, b in zip(_edge_error(current), _edge_error(legacy)))
    for i, (new, old) in enumerate(zip(new_edges, old_edges)):
        axis = i % 2
        scale = dimensions[axis]
        # The current edge can move by shift from source. Clipping to the
        # boundary moves at most that far, then V9.1 adds one inward grid step.
        budget = LEGACY_EDGE_GRID + 2 * Fraction(shift[axis]) / scale + (ex, ey)[axis]
        if abs(new - old) > budget or round(new * scale) != round(old * scale):
            return False
    return True


def _unique_matching(edges):
    owners = {}

    def augment(left, seen):
        for right in edges[left]:
            if right in seen:
                continue
            seen.add(right)
            if right not in owners or augment(owners[right], seen):
                owners[right] = left
                return True
        return False

    if not all(augment(left, set()) for left in range(len(edges))):
        return "MATERIAL_GEOMETRY_CHANGE", {}
    # An alternating cycle exists exactly when a second perfect matching
    # exists. Reject it, even when all the boxes have the same class.
    graph = {left: set() for left in range(len(edges))}
    for left, targets in enumerate(edges):
        graph[left].update(owners[right] for right in targets if owners[right] != left)
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError:
        return "AMBIGUOUS_MATCH", {}
    return None, {left: right for right, left in owners.items()}


def compare_draft(draft, proposal, *, legacy=None, dimensions=None, shifts=(), source_matches=True):
    """Classify a draft without treating overlap or a guessed pixel tolerance as equivalence."""
    if not source_matches:
        return "SOURCE_MISMATCH"
    if not _valid_boxes(draft) or not _valid_boxes(proposal):
        return "INVALID_DRAFT"
    if len(draft) != len(proposal):
        return "BOX_COUNT_CHANGE"
    if Counter(b["class_id"] for b in draft) != Counter(b["class_id"] for b in proposal):
        return "CLASS_CHANGE"
    if draft == proposal:
        return "EXACT_MATCH"
    edges = [[j for j, box in enumerate(proposal) if _numeric_match(old, box)] for old in draft]
    reason, pairs = _unique_matching(edges)
    if not reason:
        return "NUMERIC_REPRESENTATION_ONLY" if all(i == j for i, j in pairs.items()) else "ORDER_ONLY"
    if reason == "AMBIGUOUS_MATCH":
        return reason
    for j, (new, old, shift) in enumerate(zip(proposal, legacy or (), shifts)):
        if _legacy_match(new, old, dimensions, shift):
            for i, box in enumerate(draft):
                if j not in edges[i] and _numeric_match(box, old):
                    edges[i].append(j)
    reason, _ = _unique_matching(edges)
    if not reason:
        return "TECHNICALLY_EQUIVALENT_GEOMETRY"
    if reason == "MATERIAL_GEOMETRY_CHANGE":
        geometry = [[j for j, box in enumerate(proposal) if _same_geometry(old, box)] for old in draft]
        geometry_reason, _ = _unique_matching(geometry)
        if not geometry_reason:
            return "CLASS_CHANGE"
    return reason


def _coordinate(token):
    # Retain trailing zeros: the written precision is part of the evidence.
    if len(token) > 64 or not DECIMAL_COORDINATE.fullmatch(token):
        raise ValueError("INVALID_COORDINATE")
    try:
        value = Decimal(token)
    except InvalidOperation as error:
        raise ValueError("INVALID_COORDINATE") from error
    if abs(value.as_tuple().exponent) > 60:
        raise ValueError("INVALID_COORDINATE")
    return Fraction(value), Fraction(10) ** value.as_tuple().exponent / 2


def _axis(center, size, center_error, size_error, pixels):
    low, high = center - size / 2, center + size / 2
    if low >= 0 and high <= 1:
        return center, size, Fraction()

    # Keep the original size wherever possible. If the source center cannot
    # move far enough, choose the largest feasible size in its rounding cell.
    lower_center = max(0, center - center_error)
    upper_center = min(1, center + center_error)
    corrected_size = min(size, 2 * upper_center, 2 * (1 - lower_center))
    if corrected_size <= 0 or corrected_size < size - size_error:
        return None
    corrected_center = min(max(center, corrected_size / 2), 1 - corrected_size / 2)
    edge_shift = max(abs(corrected_center - corrected_size / 2 - low),
                     abs(corrected_center + corrected_size / 2 - high)) * pixels
    # Nearest-pixel quantization cannot move either edge by more than half
    # a pixel. The decimal rounding cells above are an independent restriction.
    if edge_shift > Fraction(1, 2):
        return None
    return corrected_center, corrected_size, edge_shift


def _decimal_text(value):
    with localcontext() as context:
        context.prec = 100
        return format(Decimal(value.numerator) / Decimal(value.denominator), "f")


def analyze_rounding(raw, width, height):
    """Return reason, exact proposed YOLO bytes (if eligible), and edge shifts in pixels."""
    if width <= 0 or height <= 0:
        raise ValueError("INVALID_IMAGE_DIMENSIONS")
    original = []
    for line in raw.decode("ascii").splitlines():
        tokens = line.split()
        if not tokens:
            continue
        if len(tokens) != 5 or tokens[0] not in {"0", "1"}:
            return "INVALID_CLASS_OR_ROW", None, []
        try:
            x, y, w, h = map(_coordinate, tokens[1:])
        except ValueError:
            return "INVALID_COORDINATE", None, []
        if not (0 <= x[0] <= 1 and 0 <= y[0] <= 1 and 0 < w[0] <= 1 and 0 < h[0] <= 1):
            return "INVALID_CENTER_OR_SIZE", None, []
        original.append((tokens, x, y, w, h))
    if not original or len(original) > 500:
        return "INVALID_BOX_COUNT", None, []
    proposed, shifts = [], []
    for tokens, x, y, w, h in original:
        horizontal = _axis(x[0], w[0], x[1], w[1], width)
        vertical = _axis(y[0], h[0], y[1], h[1], height)
        if horizontal is None or vertical is None:
            return "OUTSIDE_ROUNDING_BOUND", None, []
        cx, bw, dx = horizontal
        cy, bh, dy = vertical
        serialized = list(map(_decimal_text, (cx, cy, bw, bh)))
        # Validate the values as serialized, before they ever reach the UI.
        if any(abs(Fraction(value) - source) > error
               for value, (source, error) in zip(serialized, (x, y, w, h))):
            return "OUTSIDE_ROUNDING_BOUND", None, []
        proposed.append(" ".join([tokens[0], *serialized]))
        shifts.append((float(dx), float(dy)))
    if not any(dx or dy for dx, dy in shifts):
        return "NO_OUT_OF_BOUNDS_CORRECTION", None, shifts
    candidate = ("\n".join(proposed) + "\n").encode("ascii")
    label_counts(candidate)
    return "WITHIN_DECIMAL_AND_PIXEL_BOUNDS", candidate, shifts
