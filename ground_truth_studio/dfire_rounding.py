"""Propose boundary corrections consistent with the precision of the YOLO source."""
import re
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction

from scripts.week6.controlled_remediation_v9 import label_counts


DECIMAL_COORDINATE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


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
        proposed.append(" ".join([tokens[0], *map(_decimal_text, (cx, cy, bw, bh))]))
        shifts.append((float(dx), float(dy)))
    if not any(dx or dy for dx, dy in shifts):
        return "NO_OUT_OF_BOUNDS_CORRECTION", None, shifts
    candidate = ("\n".join(proposed) + "\n").encode("ascii")
    label_counts(candidate)
    return "WITHIN_DECIMAL_AND_PIXEL_BOUNDS", candidate, shifts
