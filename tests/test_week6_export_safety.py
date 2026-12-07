"""Safety regression tests for export parity claims and immutable run outputs."""

from pathlib import Path

import pytest

from scripts.export_and_benchmark_models import (
    backend_benchmark_status,
    parity_status,
    prepare_new_output_dir,
)


def test_export_success_alone_never_claims_backend_parity():
    result = parity_status("EXPORTED", runtime_available=True)
    assert result["status"] == "NOT_RUN"
    assert "max_abs_diff" not in result


def test_missing_runtime_is_reported_as_blocked_not_parity_pass():
    result = parity_status("EXPORTED", runtime_available=False)
    assert result["status"] == "BLOCKED_RUNTIME_UNAVAILABLE"
    assert backend_benchmark_status("EXPORTED", runtime_available=False) == "BLOCKED_RUNTIME_UNAVAILABLE"


def test_export_failure_is_not_reported_as_a_runtime_measurement():
    assert backend_benchmark_status("FAILED", runtime_available=True) == "EXPORT_FAILED"
    assert parity_status("FAILED", runtime_available=True)["status"] == "EXPORT_FAILED"
    assert parity_status("BLOCKED_DEPENDENCY_UNAVAILABLE", runtime_available=False)["status"] == "BLOCKED_EXPORT_UNAVAILABLE"


def test_existing_output_directory_is_never_reused(tmp_path: Path):
    output = tmp_path / "existing-run"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("prior artifact", encoding="utf-8")

    with pytest.raises(FileExistsError):
        prepare_new_output_dir(output)

    assert marker.read_text(encoding="utf-8") == "prior artifact"
