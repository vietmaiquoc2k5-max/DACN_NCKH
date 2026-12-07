"""Exercise K/N and day/night on self-contained synthetic timelines."""

import json

from src.event_eval import Event, FrameDetection
from src.week6_event_metrics import Observation, compare_pipelines


def run_fixture() -> dict:
    policy = {"merge_gap_sec": 2.0, "feature_threshold": .02, "cooldown_sec": 5.0}
    observations = {
        "day": Observation("synthetic_day", "synthetic_cam_a", "positive", 12.0),
        "night": Observation("synthetic_night", "synthetic_cam_b", "negative", 12.0),
    }
    truth = [Event("synthetic_day", "synthetic_cam_a", "FIRE", 0.0, 3.0)]
    hit = {"label": "FIRE", "confidence": .9, "track_id": 1, "temporal_score": .04}
    frames = {
        name: [FrameDetection(obs.video_id, obs.camera_id, float(second),
                              (hit,) if second < (3 if name == "day" else 1) else ())
               for second in range(12)]
        for name, obs in observations.items()
    }

    def run(strata, k, n):
        clips = [observations[name] for name in strata]
        ids = {clip.video_id for clip in clips}
        samples = [sample for name in strata for sample in frames[name]]
        result = compare_pipelines(
            clips, [event for event in truth if event.video_id in ids], samples, samples,
            {"conf": .35, "k": k, "n": n}, policy,
            common_coverage={clip.video_id: [(0.0, clip.duration_sec)] for clip in clips},
        )
        return {side: result[side]["metrics"] for side in ("baseline", "temporal")}

    return {
        "scope": "SYNTHETIC_ONLY",
        "kn": [{"k": k, "n": n, **run(("day", "night"), k, n)} for k, n in ((2, 8), (3, 8), (4, 10))],
        "strata": {name: run((name,), 3, 8) for name in observations},
    }


if __name__ == "__main__":
    print(json.dumps(run_fixture(), indent=2, allow_nan=False))
