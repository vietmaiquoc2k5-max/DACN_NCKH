"""Check B2 checkpoint discovery without loading weights or evaluating models."""

from scripts.week6.eval_mt2_standardized import find_b2_checkpoints


def test_b2_checkpoint_discovery_ignores_directories_and_unrelated_weights(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    (models / "mobilenetv3_b2.pt").mkdir()
    (models / "unrelated.pt").touch()
    assert find_b2_checkpoints(tmp_path) == []


def test_b2_checkpoint_discovery_accepts_trainer_output_and_historical_weights(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    canonical = models / "mobilenetv3_b2.pt"
    canonical.touch()
    legacy = models / "baseline_b2_legacy.pth"
    legacy.touch()
    assert find_b2_checkpoints(tmp_path) == [legacy, canonical]
