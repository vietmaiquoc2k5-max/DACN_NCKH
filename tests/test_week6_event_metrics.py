import math

import pytest

from src.event_eval import Event, FrameDetection
from src.week6_event_metrics import Observation, compare_pipelines, score_events


def event(video, start, end, label="FIRE"):
    return Event(video, "cam", label, start, end)


def test_manual_boundaries_duplicates_and_exposure():
    exposures = [Observation("pos","cam","positive",120), Observation("neg","cam","negative",1800),
                 Observation("other","cam","negative",1800)]
    truth = [event("pos",20,23),event("pos",70,75)]
    alerts = [event("pos",10,20),event("pos",30,30),event("pos",81,82),event("neg",1,2)]
    summary = score_events(exposures,truth,alerts)
    assert summary["metrics"] == dict(event_recall=.5,video_event_recall=1,event_precision=.25,
                                      mean_delay_sec=0,negative_observation_sec=3600,far_per_hour=1)
    assert summary["counts"]["duplicate_alerts"] == 1
    assert summary["counts"]["other_unmatched_positive_alerts"] == 1
    assert summary["counts"]["missed"] == 1
    assert summary["per_video"]["other"]["negative_observation_sec"] == 1800
    assert summary["per_video"]["other"]["counts"]["negative_false_alarms"] == 0


def test_empty_denominators_and_clear_negative():
    result = score_events([Observation("neg","cam","negative",0)],[],[])
    assert all(result["metrics"][k] is None for k in ("event_precision","event_recall","far_per_hour","mean_delay_sec"))
    assert score_events([Observation("neg","cam","negative",3600)],[],[])["metrics"]["far_per_hour"] == 0


def test_pairing_counts_real_temporal_hits_and_rejects_pts_drift():
    clips = [Observation("pos","cam","positive",30),Observation("neg","cam","negative",1800)]
    truth = [event("pos",0,5)]
    d = {"label":"FIRE","confidence":.9,"track_id":5,"temporal_score":.04}
    raw = [FrameDetection(v,"cam",float(i), (d,) if v=="pos" or i==0 else ())
           for v in ("pos","neg") for i in range(4)]
    config = {"conf":.35,"k":3,"n":8}
    policy = {"merge_gap_sec":2,"feature_threshold":.02,"cooldown_sec":5}
    measured=compare_pipelines(clips,truth,raw,raw,config,policy,
                               common_coverage={"pos": [(0, 30)], "neg": [(0, 1800)]})
    assert measured["baseline"]["metrics"]["far_per_hour"] == 2
    assert measured["temporal"]["metrics"]["mean_delay_sec"] == 2
    assert measured["temporal"]["metrics"]["far_per_hour"] == 0
    assert measured["comparison"] == {"far_reduction_fraction":1,"video_recall_drop_pp":0}
    with pytest.raises(ValueError,match="unique frame keys"):
        compare_pipelines(clips,truth,raw,raw[:-1],config,policy)


@pytest.mark.parametrize("bad",[math.nan,math.inf,-1])
def test_rejects_invalid_observation_duration(bad):
    with pytest.raises(ValueError):
        score_events([Observation("neg","cam","negative",bad)],[],[])


def test_only_onset_tolerance_with_same_label_and_camera():
    row = Observation("p","cam","positive",100)
    truth = [event("p",20,50)]
    for times,expected in [((9.999,30),0),((10,19.999),0),((10,20),1),((30,30),1),((30.001,40),0)]:
        assert score_events([row],truth,[event("p",*times)])["counts"]["matched"] == expected
    assert score_events([row],truth,[event("p",30,31,"SMOKE")])["counts"]["matched"] == 0
    with pytest.raises(ValueError,match="outside"):
        score_events([row],truth,[Event("p","other","FIRE",20,21)])


def test_matching_maximizes_cardinality_even_with_expensive_reassignment():
    row = Observation("p", "cam", "positive", 12_000)
    truth = [event("p", 0, 10_000), event("p", 5_000, 11_000)]
    alerts = [event("p", 5_000, 5_000), event("p", 10_001, 10_001)]
    result = score_events([row], truth, alerts, tolerance_sec=5_001)
    assert result["counts"]["matched"] == 2
    assert result["metrics"]["event_precision"] == 1
    assert result["metrics"]["mean_delay_sec"] == 5_000.5


def test_duplicate_ground_truth_cannot_turn_duplicate_alerts_into_matches():
    gt = event("p", 1, 5)
    with pytest.raises(ValueError, match="Duplicate ground truth event"):
        score_events([Observation("p", "cam", "positive", 10)], [gt, gt], [gt, gt])


@pytest.mark.parametrize(("key", "value"), [
    ("conf", None), ("conf", "0.35"), ("conf", math.nan), ("conf", 1.01),
    ("k", False), ("k", 1.5), ("n", 1),
    ("merge_gap_sec", math.inf), ("feature_threshold", -1), ("cooldown_sec", None),
])
def test_pipeline_configuration_fails_closed(key, value):
    config = {"conf": .35, "k": 2, "n": 3}
    protocol = {"merge_gap_sec": 2, "feature_threshold": .02, "cooldown_sec": 5}
    settings = config if key in config else protocol
    if value is None:
        del settings[key]
    else:
        settings[key] = value
    with pytest.raises(ValueError, match=key):
        compare_pipelines([], [], [], [], config, protocol)


@pytest.mark.parametrize(("timestamp", "message"), [
    (2, "Frame outside observation"), (math.nan, "Frame outside observation"),
    (False, "Frame outside observation"),
])
def test_pipeline_rejects_invalid_timestamp(timestamp, message):
    frame = FrameDetection("neg", "cam", timestamp, ())
    with pytest.raises(ValueError, match=message):
        compare_pipelines([Observation("neg", "cam", "negative", 1)], [], [frame], [frame],
                          {"conf": .35, "k": 1, "n": 1},
                          {"merge_gap_sec": 2, "feature_threshold": .02, "cooldown_sec": 5})


def test_pipeline_leaves_missing_observations_undefined_and_rejects_duplicate_keys():
    rows = [Observation("neg", "cam", "negative", 1)]
    frame = FrameDetection("neg", "cam", 0, ())
    config = {"conf": .35, "k": 1, "n": 1}
    policy = {"merge_gap_sec": 2, "feature_threshold": .02, "cooldown_sec": 5}
    result = compare_pipelines(rows, [], [], [], config, policy, common_coverage={"neg": [(0, 1)]})
    assert result["baseline"]["metrics"]["far_per_hour"] is None
    assert result["coverage"]["complete_paired_video_ids"] == []
    with pytest.raises(ValueError, match="unique frame keys"):
        compare_pipelines(rows, [], [frame, frame], [frame, frame], config, policy)


def test_partial_coverage_and_absent_gt_do_not_create_denominators():
    clips = [Observation("pos", "cam", "positive", 4), Observation("neg", "cam", "negative", 4)]
    frames = [FrameDetection(video.video_id, "cam", 0, ()) for video in clips]
    result = compare_pipelines(
        clips, [], frames, frames, {"conf": .35, "k": 1, "n": 1},
        {"merge_gap_sec": 2, "feature_threshold": .02, "cooldown_sec": 5},
        common_coverage={"pos": [(0, 4)], "neg": [(0, 1), (2, 4)]},
    )
    assert result["baseline"]["metrics"]["event_recall"] is None
    assert result["temporal"]["metrics"]["far_per_hour"] is None


def test_synthetic_kn_and_day_night_runner():
    from scripts.week6.synthetic_event_ablation import run_fixture

    output = run_fixture()
    assert output["scope"] == "SYNTHETIC_ONLY"
    assert [row["temporal"]["event_recall"] for row in output["kn"]] == [1.0, 1.0, 0.0]
    assert output["strata"]["day"]["temporal"]["far_per_hour"] is None
    assert output["strata"]["night"]["temporal"]["event_recall"] is None


@pytest.mark.parametrize(("key", "value", "message"), [
    ("confidence", math.inf, "Invalid frame detection"),
    ("label", "BACKGROUND", "Invalid frame detection"),
    ("track_id", True, "valid track"),
    ("temporal_score", -0.01, "valid track"),
])
def test_pipeline_rejects_invalid_detection_fields(key, value, message):
    detection = {"label": "FIRE", "confidence": .9, "track_id": 1, "temporal_score": .1}
    detection[key] = value
    frame = FrameDetection("neg", "cam", 0, (detection,))
    with pytest.raises(ValueError, match=message):
        compare_pipelines([Observation("neg", "cam", "negative", 1)], [], [frame], [frame],
                          {"conf": .35, "k": 1, "n": 1},
                          {"merge_gap_sec": 2, "feature_threshold": .02, "cooldown_sec": 5})
