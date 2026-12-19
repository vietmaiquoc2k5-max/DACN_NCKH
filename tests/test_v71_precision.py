"""Precision argument compatibility without suppressing framework warnings."""
from unittest.mock import patch

from src.detector import _fp16_options


def test_precision_keyword_selection():
    with patch("ultralytics.utils.DEFAULT_CFG_DICT", {"quantize": None}, create=True):
        assert _fp16_options() == {"quantize": 16}
    with patch("ultralytics.utils.DEFAULT_CFG_DICT", {"half": False}, create=True):
        assert _fp16_options() == {"half": True}
