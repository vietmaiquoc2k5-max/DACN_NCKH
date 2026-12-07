"""Validation-only event evaluation for paired detector and tracked samples."""
from collections import Counter
from dataclasses import asdict, dataclass
from math import fsum
from typing import Mapping, Sequence

from src.event_eval import (
    Event, FrameDetection, frame_detections_to_events, is_timely_onset_match,
    max_cardinality_min_cost_matching,
)


@dataclass(frozen=True)
class Observation:
    video_id: str
    camera_id: str
    kind: str
    duration_sec: float


def _finite_nonnegative(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < float("inf")


def score_events(
    observations: Sequence[Observation],
    truth: Sequence[Event],
    alerts: Sequence[Event],
    tolerance_sec: float = 10.0,
) -> dict:
    """Return micro-average metrics and per-video counts on complete observations.

    Undefined ratios are null. Matching is inclusive at protocol onset boundaries.
    An unmatched alert eligible for a matched event is a duplicate, still counted
    in the precision denominator. FAR uses the negative durations supplied by the
    caller, who must establish admissibility and coverage before scientific use.
    """
    by_video = {}
    for video in observations:
        if (not video.video_id or not video.camera_id or video.video_id in by_video
                or video.kind not in {"positive", "negative"}
                or not _finite_nonnegative(video.duration_sec)):
            raise ValueError("Invalid or duplicate video observation")
        if video.kind == "positive" and video.duration_sec == 0:
            raise ValueError("Positive observation has no duration")
        by_video[video.video_id] = video
    if not _finite_nonnegative(tolerance_sec):
        raise ValueError("Invalid onset tolerance")

    def group(events):
        result = {key: [] for key in by_video}
        for event in events:
            video = by_video.get(event.video_id)
            if (not video or event.camera_id != video.camera_id or event.label not in {"FIRE", "SMOKE"}
                    or not _finite_nonnegative(event.start_sec) or not _finite_nonnegative(event.end_sec)
                    or not 0 <= event.start_sec <= event.end_sec <= video.duration_sec):
                raise ValueError("Event lies outside declared observation")
            result[event.video_id].append(event)
        return {key: sorted(rows, key=lambda row: (row.start_sec, row.end_sec, row.label, row.confidence))
                for key, rows in result.items()}

    gold, predicted = group(truth), group(alerts)
    truth_keys = {(event.video_id, event.camera_id, event.label, event.start_sec, event.end_sec) for event in truth}
    if len(truth_keys) != len(truth):
        raise ValueError("Duplicate ground truth event")
    totals = Counter()
    delays, negatives, matches, missed, unmatched = [], [], [], [], []
    per_video = {}
    for key, video in sorted(by_video.items()):
        gts, preds = gold[key], predicted[key]
        if (gts and video.kind != "positive") or (preds and not video.duration_sec):
            raise ValueError("Observation kind disagrees with events or duration")
        costs = [[max(0.0, pred.start_sec - gt.start_sec)
                  if is_timely_onset_match(gt, pred, tolerance_sec) else None
                  for pred in preds] for gt in gts]
        pairs = max_cardinality_min_cost_matching(costs) if preds and gts else []
        used_gt = {i for i, _ in pairs}
        used_preds = {j for _, j in pairs}
        for i, j in pairs:
            delay = costs[i][j]
            delays.append(delay)
            matches.append({"truth": asdict(gts[i]), "alert": asdict(preds[j]), "delay_sec": delay})
        missed.extend(asdict(gt) for i, gt in enumerate(gts) if i not in used_gt)
        kinds = Counter()
        for j, pred in enumerate(preds):
            if j in used_preds:
                continue
            if video.kind == "negative":
                kind = "negative_false_alarms"
            elif any(costs[i][j] is not None for i in used_gt):
                kind = "duplicate_alerts"
            else:
                kind = "other_unmatched_positive_alerts"
            kinds[kind] += 1
            unmatched.append({"kind":kind, **asdict(pred)})
        counts = {name: kinds[name] for name in (
            "negative_false_alarms", "duplicate_alerts", "other_unmatched_positive_alerts")}
        counts.update(true_events=len(gts), alerts=len(preds), matched=len(pairs),
                      missed=len(gts)-len(pairs), positive_videos=int(bool(gts)),
                      recalled_videos=int(bool(pairs)))
        exposure = video.duration_sec if video.kind == "negative" else 0.0
        negatives.append(exposure)
        totals.update(counts)
        per_video[key] = {"counts": counts, "negative_observation_sec": exposure}
    negative_seconds = fsum(negatives)
    for name in ("true_events","alerts","matched","missed","positive_videos","recalled_videos",
                 "negative_false_alarms","duplicate_alerts","other_unmatched_positive_alerts"):
        totals.setdefault(name, 0)

    def ratio(numerator, denominator):
        return numerator / denominator if denominator else None

    return {
        "counts":dict(totals), "per_video":per_video, "matches":matches,
        "missed_events":missed, "unmatched_alerts":unmatched,
        "metrics":{
            "event_recall":ratio(totals["matched"],totals["true_events"]),
            "video_event_recall":ratio(totals["recalled_videos"],totals["positive_videos"]),
            "event_precision":ratio(totals["matched"],totals["alerts"]),
            "mean_delay_sec":ratio(fsum(delays),len(delays)),
            "negative_observation_sec":negative_seconds,
            "far_per_hour":ratio(totals["negative_false_alarms"],negative_seconds/3600),
        },
    }


def compare_pipelines(
    observations: Sequence[Observation],
    truth: Sequence[Event],
    raw: Sequence[FrameDetection],
    tracked: Sequence[FrameDetection],
    config: Mapping[str, object],
    protocol: Mapping[str, object],
    *,
    common_coverage: Mapping[str, Sequence[tuple[float, float]]] | None = None,
) -> dict:
    """Score only complete common coverage. The caller must verify the interval ledger."""
    confidence = config.get("conf")
    k, n = config.get("k"), config.get("n")
    if not _finite_nonnegative(confidence) or confidence > 1:
        raise ValueError("Config conf must be a finite number in [0, 1]")
    if type(k) is not int or type(n) is not int or not 1 <= k <= n:
        raise ValueError("Config k and n must be integers with 1 <= k <= n")
    for key in ("merge_gap_sec", "feature_threshold", "cooldown_sec"):
        if not _finite_nonnegative(protocol.get(key)):
            raise ValueError(f"Protocol {key} must be finite and non-negative")

    raw_keys = [(f.video_id, f.camera_id, f.timestamp_sec) for f in raw]
    tracked_keys = [(f.video_id, f.camera_id, f.timestamp_sec) for f in tracked]
    if raw_keys != tracked_keys or len(set(raw_keys)) != len(raw_keys):
        raise ValueError("Raw and tracked streams must share unique frame keys")
    videos = {row.video_id: row for row in observations}
    for video, camera, timestamp in raw_keys:
        observed = videos.get(video)
        if (not observed or observed.camera_id != camera
                or not _finite_nonnegative(timestamp)
                or not _finite_nonnegative(observed.duration_sec)
                or timestamp > observed.duration_sec):
            raise ValueError("Frame outside observation")
    sampled = {video for video, _, _ in raw_keys}
    complete = set()
    for key, intervals in (common_coverage or {}).items():
        video = videos.get(key)
        if video is None:
            raise ValueError("Coverage names an unknown observation")
        end = 0.0
        continuous = True
        for start, stop in intervals:
            if (not _finite_nonnegative(start) or not _finite_nonnegative(stop)
                    or not end <= start < stop <= video.duration_sec):
                raise ValueError("Coverage intervals are invalid, overlapping or out of order")
            continuous &= start == end
            end = stop
        if continuous and end == video.duration_sec and key in sampled and end > 0:
            complete.add(key)
    for frames, needs_track in ((raw, False), (tracked, True)):
        for frame in frames:
            for det in frame.detections:
                conf = det.get("confidence")
                if det.get("label") not in {"FIRE", "SMOKE"} or not _finite_nonnegative(conf) or conf > 1:
                    raise ValueError("Invalid frame detection")
                if needs_track and (type(det.get("track_id")) is not int or det["track_id"] <= 0
                                    or not _finite_nonnegative(det.get("temporal_score"))):
                    raise ValueError("Tracked detections require a valid track and feature score")
    common = dict(confidence_threshold=confidence, confirm_k=k,
                  window_n=n, max_event_gap_sec=protocol["merge_gap_sec"])
    baseline, _ = frame_detections_to_events(raw, **common)
    _, temporal = frame_detections_to_events(
        tracked, **common, feature_threshold=protocol["feature_threshold"],
        cooldown_sec=protocol["cooldown_sec"])
    a = score_events(observations, truth, baseline)
    b = score_events(observations, truth, temporal)
    positives = {video.video_id for video in observations if video.kind == "positive"}
    negatives = {video.video_id for video in observations if video.kind == "negative" and video.duration_sec > 0}
    valid_gt = {event.video_id for event in truth}
    positive_ready = bool(positives) and positives <= complete and positives <= valid_gt
    negative_ready = bool(negatives) and negatives <= complete
    for result in (a, b):
        metrics = result["metrics"]
        if not positive_ready:
            for key in ("event_recall", "video_event_recall", "mean_delay_sec"):
                metrics[key] = None
        if not negative_ready:
            metrics["far_per_hour"] = None
            metrics["negative_observation_sec"] = None if negatives else 0.0
        if (positives and not positive_ready) or (negatives and not negative_ready):
            metrics["event_precision"] = None
        recall, precision = metrics["event_recall"], metrics["event_precision"]
        metrics["event_f1"] = (2 * recall * precision / (recall + precision)
                               if recall is not None and precision is not None and recall + precision
                               else 0.0 if recall == precision == 0 else None)
    far_a, far_b = (x["metrics"]["far_per_hour"] for x in (a,b))
    recall_a, recall_b = (x["metrics"]["video_event_recall"] for x in (a,b))
    return {"baseline":a, "temporal":b, "coverage":{
        "complete_paired_video_ids": sorted(complete),
        "positive_denominator_available": positive_ready,
        "negative_denominator_available": negative_ready,
    }, "comparison":{
        "far_reduction_fraction":1 - far_b/far_a if far_a and far_b is not None else None,
        "video_recall_drop_pp":100*(recall_a-recall_b) if recall_a is not None and recall_b is not None else None,
    }}
