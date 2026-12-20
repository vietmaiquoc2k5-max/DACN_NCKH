"""Contract fixtures for paired lighting and K/N replay."""
import pytest

from scripts.replay_v7_events import evaluate_scope, replay


def test_refuse_unapproved_replay(tmp_path):
    with pytest.raises(PermissionError):
        replay(tmp_path, tmp_path, "", tmp_path, tmp_path, False)


def test_paired_lighting_and_kn():
    rows = [dict(split="val", lighting=light,
                 observation=dict(video_id=light, camera_id="c", kind="negative", duration_sec=10),
                 frames=[dict(timestamp_sec=t, raw=[dict(label="FIRE", confidence=.9)],
                              tracked=[dict(label="FIRE", confidence=.9, track_id=1, temporal_score=.8)])
                         for t in (0, 1)]) for light in ("day", "night")]
    protocol = dict(merge_gap_sec=2, feature_threshold=.02, cooldown_sec=5)
    cfg = dict(lighting="day", detector=dict(conf=.35, k=2, n=8))
    assert evaluate_scope(rows, [], cfg, protocol)["temporal"]["metrics"]["negative_observation_sec"] is None
    for row in rows:
        row["common_coverage"] = [(0, 10)]
    result = evaluate_scope(rows, [], cfg, protocol)
    assert result["temporal"]["metrics"]["negative_observation_sec"] == 10
    assert result["temporal"]["counts"]["negative_false_alarms"] == 1
    cfg["detector"]["k"] = 3
    cfg["lighting"] = "all"
    result = evaluate_scope(rows, [], cfg, protocol)
    assert result["temporal"]["metrics"]["negative_observation_sec"] == 20
    assert result["temporal"]["counts"]["negative_false_alarms"] == 0
    rows[0]["split"] = "test"
    with pytest.raises(ValueError):
        evaluate_scope(rows, [], cfg, protocol)
