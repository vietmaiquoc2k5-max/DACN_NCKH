import numpy as np
import pytest

from scripts.week6.run_export_parity_and_bench import _compare_outputs


@pytest.mark.parametrize("case", ["empty", "missing-frame", "broadcastable-shape", "nan", "fp16"])
def test_parity_requires_complete_finite_fp32_outputs(case):
    output = np.zeros((1, 6, 8), dtype=np.float32)
    reference = [output]
    candidates = [output.copy()]
    if case == "empty":
        reference = candidates = []
    elif case == "missing-frame":
        reference.append(output)
    elif case == "broadcastable-shape":
        candidates = [output[:, :, :1]]
    elif case == "nan":
        candidates[0][0, 0, 0] = np.nan
    elif case == "fp16":
        candidates = [output.astype(np.float16)]

    if case in {"empty", "missing-frame", "broadcastable-shape"}:
        report = _compare_outputs(reference, candidates)
        assert report["shape_mismatch"] and not report["parity_pass_fp32"]
    else:
        with pytest.raises(ValueError):
            _compare_outputs(reference, candidates)


def test_parity_preserves_raw_coordinate_tolerance():
    output = np.zeros((1, 6, 8), dtype=np.float32)
    candidate = output.copy()
    candidate[0, 0, 0] = 0.02
    assert _compare_outputs([output], [output])["parity_pass_fp32"]
    assert not _compare_outputs([output], [candidate])["parity_pass_fp32"]
