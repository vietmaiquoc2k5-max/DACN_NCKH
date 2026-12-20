"""No network, official data or model initialization required."""
import argparse
from pathlib import Path

import pytest

from scripts import rtdetr_r18 as runner


@pytest.mark.parametrize("line", ["2 .5 .5 .5 .5", "1 nan .2 .1 .1", "0 .1 .5 .5 .5", "1 .5 .5 0 0"])
def test_reject_invalid_boxes(line: str) -> None:
    with pytest.raises(ValueError):
        runner.parse_boxes([line])


def test_empty_and_two_classes() -> None:
    assert runner.parse_boxes([]) == ([], [])
    assert runner.parse_boxes(["0 .5 .5 1 1", "1 .4 .4 .2 .2"])[0] == [0, 1]


def test_three_seeds() -> None:
    rows = [dict(seed=s, protocol="a", metrics=dict(fps=i)) for i, s in enumerate(runner.SEEDS)]
    assert runner.summarize(rows)["fps"] == dict(mean=1, sd=1)
    for changed in (dict(seed=123), dict(protocol="b"), dict(metrics=dict(fps=None))):
        with pytest.raises(ValueError):
            runner.summarize(rows[:2] + [dict(rows[2], **changed)])


def test_wrong_parent(tmp_path: Path) -> None:
    (tmp_path / "config.json").write_text("{}")
    with pytest.raises(ValueError):
        runner.verify(tmp_path)


@pytest.mark.parametrize("mode", ["train", "eval"])
def test_guard_precedes_model(tmp_path: Path, monkeypatch, mode: str) -> None:
    monkeypatch.delenv("FIREWATCH_TRAINING_PERMIT", raising=False)
    monkeypatch.setattr(runner, "split_fingerprint", lambda _: "a" * 64)
    args = argparse.Namespace(seed=42, device="cpu", epochs=1, mode=mode, data=tmp_path,
                              checkpoint=tmp_path / "missing.pt", weights=tmp_path)
    with pytest.raises(PermissionError):
        runner.execute(args, tmp_path / "out")
    assert not (tmp_path / "out").exists()
