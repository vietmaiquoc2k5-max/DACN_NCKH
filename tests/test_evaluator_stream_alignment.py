"""Evaluation must reject missing or extra predictions on every Python version."""

import pytest

from scripts.evaluate_firewatch_v23 import strict_zip


@pytest.mark.parametrize("sizes", [(2, 1, 2), (1, 2, 2), (2, 2, 1), (2, 2, 3)])
def test_unequal_prediction_streams_are_rejected(sizes):
    streams = (iter(range(size)) for size in sizes)
    with pytest.raises(ValueError, match="different lengths"):
        list(strict_zip(*streams))


def test_aligned_prediction_streams_preserve_order():
    assert list(strict_zip(iter(["a", "b"]), iter([1, 2]), iter([3, 4]))) == [
        ("a", 1, 3), ("b", 2, 4),
    ]
