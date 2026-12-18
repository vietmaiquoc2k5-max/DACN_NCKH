"""Ensure planning is deterministic and does not mutate previous run directories."""
import hashlib
import json
from pathlib import Path

import pytest

from scripts.plan_v7_runs import build_plan, write_plan


def test_matrix_isolated_and_reproducible(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    write_plan(first)
    with pytest.raises(FileExistsError):
        write_plan(first)
    write_plan(second)
    assert (first / "EXECUTION_MATRIX.csv").read_bytes() == (second / "EXECUTION_MATRIX.csv").read_bytes()
    rows = build_plan()
    assert len(rows) == 60
    for row in rows:
        assert row["status"] == "BLOCKED"
        config = (first / row["output_dir"] / "config.json").read_bytes()
        assert hashlib.sha256(config).hexdigest() == row["config_sha256"]
        assert json.loads(config)["split"] == "val"
    sweep = [json.loads(r["config"]) for r in rows if r["week"] == 6]
    assert len(sweep) == 27
    assert {c["lighting"] for c in sweep} == {"all", "day", "night"}
    assert {(c["detector"]["k"], c["detector"]["n"]) for c in sweep} == {(2, 8), (3, 8), (4, 10)}
