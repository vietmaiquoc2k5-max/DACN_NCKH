import pytest

from src.temporal_features import TemporalFeatureResult
from src.temporal_verifier import DetectionBox, TemporalVerifier


@pytest.fixture
def synthetic_sequence():
    detection = DetectionBox(1, "FIRE", 0.90, (15, 15, 25, 25), (0.2, 0.2, 0.1, 0.1), 77)
    dynamic = TemporalFeatureResult(0.0, 0.0, 0.0, 0.04, 0.0)
    return detection, dynamic


def verifier(exclusion_zones=None):
    return TemporalVerifier(8, 3, 2, 5.0, exclusion_zones=exclusion_zones, feature_threshold=0.02)


def observe(state, fixture, timestamp, include_feature=True):
    box, feature = fixture
    feature_map = {box.track_id: feature} if include_feature else {}
    return state.update([box], tracks_assigned=True, feature_map=feature_map, timestamp_sec=timestamp)


def test_interleaved_streams_keep_hits_features_and_cooldown_local(synthetic_sequence):
    first, second = verifier(), verifier()
    for timestamp in (0.0, 1.0):
        assert not observe(first, synthetic_sequence, timestamp)["should_trigger_db_alert"]
    assert not observe(second, synthetic_sequence, 1.0)["should_trigger_db_alert"]
    assert observe(first, synthetic_sequence, 2.0)["should_trigger_db_alert"]
    assert not observe(second, synthetic_sequence, 2.0)["should_trigger_db_alert"]
    assert not observe(first, synthetic_sequence, 3.0)["should_trigger_db_alert"]
    assert observe(second, synthetic_sequence, 3.0)["should_trigger_db_alert"]
    assert observe(first, synthetic_sequence, 7.0)["should_trigger_db_alert"]
    assert not observe(second, synthetic_sequence, 7.0)["should_trigger_db_alert"]


def test_missing_features_and_roi_prevent_confirmation(synthetic_sequence):
    missing, excluded = verifier(), verifier([(0.1, 0.1, 0.3, 0.3)])
    for timestamp in (0.0, 1.0, 2.0):
        without_feature = observe(missing, synthetic_sequence, timestamp, include_feature=False)
        inside_roi = observe(excluded, synthetic_sequence, timestamp)
    assert without_feature["alert_level"] == "SUSPECT"
    assert not without_feature["should_trigger_db_alert"]
    assert inside_roi["alert_level"] == "SAFE"
    assert inside_roi["valid_boxes"] == []
