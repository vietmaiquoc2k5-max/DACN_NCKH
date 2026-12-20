"""Storage bounds for profiler sampling and short-lived detector tracks."""

import ctypes

import numpy as np

from scripts.profile_firewatch_v2 import _process_memory_stats, _windows_process_memory_reader
from src.bytetrack_adapter import ByteTrackAdapter
from src.config import ByteTrackSettings
from src.temporal_features import TemporalFeatureExtractor
from src.temporal_verifier import DetectionBox


def test_process_memory_samples_do_not_retain_ctypes_pointer_types():
    rss, _, reason = _process_memory_stats()
    assert rss is not None, reason
    cache = getattr(ctypes, "_pointer_type_cache", None)
    before = len(cache) if hasattr(cache, "__len__") else None
    misses = _windows_process_memory_reader.cache_info().misses
    for _ in range(80):
        assert _process_memory_stats()[0] is not None
    assert _windows_process_memory_reader.cache_info().misses == misses
    if before is not None:
        assert len(cache) == before


def test_expired_track_ids_and_feature_histories_are_released():
    tracker = ByteTrackAdapter(settings=ByteTrackSettings(track_buffer=3))
    features = TemporalFeatureExtractor()
    frame = np.full((64, 64, 3), 100, dtype=np.uint8)
    distinct = set()

    for cycle in range(35):
        for tick in range(9):
            boxes = [DetectionBox(1, "FIRE", .95, (8, 8, 30, 30), (.3, .3, .34, .34))] if tick < 2 else []
            tracked = tracker.update(boxes)
            for retired in tracker.take_retired_track_ids():
                features.reset_track(retired)
            for box in tracked:
                if box.track_id > 0:
                    distinct.add(box.track_id)
                    features.update(box.track_id, frame, box.xyxy, cycle + tick * .04)

        assert not tracker._track_id_map
        assert not features._history

    assert len(distinct) == 35


def test_temporarily_lost_track_retains_id_and_reassociates():
    tracker = ByteTrackAdapter(settings=ByteTrackSettings(track_buffer=5))

    def detection():
        return DetectionBox(1, "FIRE", .95, (8, 8, 30, 30), (.3, .3, .34, .34))

    tracker.update([detection()])
    track_id = tracker.update([detection()])[0].track_id
    assert track_id > 0
    tracker.update([])
    assert not tracker.take_retired_track_ids()
    assert tracker.update([detection()])[0].track_id == track_id
