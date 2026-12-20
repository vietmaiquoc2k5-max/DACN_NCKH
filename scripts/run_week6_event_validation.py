"""Scope-authorized Validation event evaluation from pinned native-PTS detector traces."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.event_eval import Event, FrameDetection
from src.scientific_gate_scope import digest_file, pinned_json, timeline
from src.trust_verifier import evaluate_scientific_gate_bundle
from src.week6_event_metrics import Observation, compare_pipelines
from src.week6_native_trace import capture_clip, frame_processor, sample_grid


def emissions(config, clips, truth, plan, clocks):
    observations, events, raw, tracked = [], [], [], []
    coverage = {}
    if config.get("stratum") not in (None, "DAY", "NIGHT"):
        raise ValueError("Invalid evaluation stratum")
    if set(clips) != set(clocks):
        raise ValueError("Full official cohort trace coverage required")
    for vid, clip in sorted(clips.items()):
        ticks, end, scale = clocks[vid]
        camera = vid
        duration = float((end - ticks[0]) * scale)
        if clip.get("stratum") not in ("DAY", "NIGHT", "UNKNOWN"):
            raise ValueError("Invalid trace stratum")
        if clip.get("stratum") in ("DAY", "NIGHT") and clip.get("stratum_evidence_sha256") != plan.get("strata", {}).get(vid):
            raise ValueError("Stratum requires its pinned source evidence")
        if clip.get("stratum") in ("DAY", "NIGHT") and not clip.get("stratum_evidence_sha256"):
            raise ValueError("Stratum evidence is missing")
        if (clip.get("decode_errors") != 0 or clip.get("dropped_frames") != 0
                or clip.get("decoded_frames") != len(ticks) or clip.get("eof") != "NORMAL_EOF"):
            raise ValueError("Incomplete full-duration decode")
        selected = list(sample_grid(ticks, scale, plan["sample_fps"]))
        frames = clip["frames"]
        if [f["pts"] for f in frames] != selected:
            raise ValueError("Missing, duplicate, or misaligned native PTS samples")
        if config.get("stratum") and clip["stratum"] != config["stratum"]:
            continue
        kind = "positive" if vid in truth else "negative"
        observations.append(Observation(vid, camera, kind, duration))
        coverage[vid] = [(0.0, duration)]
        for item in truth.get(vid, []):
            for a,b in item["intervals_pts"]:
                events.append(Event(vid,camera,item["label"],float((a-ticks[0])*scale),float((b-ticks[0])*scale)))
        for frame in frames:
            at = float((frame["pts"] - ticks[0]) * scale)
            raw.append(FrameDetection(vid, camera, at, tuple(frame["raw"])))
            tracked.append(FrameDetection(vid, camera, at, tuple(frame["tracked"])))
    if not observations:
        raise ValueError("Requested stratum has no verified clips")
    result = compare_pipelines(observations,events,raw,tracked,config,plan["event_policy"],common_coverage=coverage)
    for side in ("baseline","temporal"):
        delays = sorted(row["delay_sec"] for row in result[side]["matches"])
        for p in (50, 95):
            result[side]["metrics"][f"p{p}_delay_sec"] = delays[(len(delays)*p+99)//100-1] if delays else None
    return result


def select_operating_point(results, rule):
    """Apply the predeclared constraints, then minimize FAR, delay, and stable ID."""
    candidates = []
    for config_id, result in results.items():
        m = result["temporal"]["metrics"]
        a = result["baseline"]["metrics"]
        if (m["far_per_hour"] is None or m["event_recall"] is None or a["event_recall"] is None
                or m["mean_delay_sec"] is None or result["comparison"]["far_reduction_fraction"] is None):
            continue
        if (result["comparison"]["far_reduction_fraction"] >= rule["min_far_reduction"]
                and a["event_recall"] - m["event_recall"] <= rule["max_event_recall_loss"]
                and m["mean_delay_sec"] <= rule["max_mean_delay_sec"]):
            candidates.append((m["far_per_hour"], -m["event_recall"], m["mean_delay_sec"], config_id))
    return min(candidates)[-1] if candidates else None


def authorization(operator_path):
    raw_operator = operator_path.read_bytes()
    operator = json.loads(raw_operator)
    if operator.get("schema") != "firewatch-operator-scope-v1":
        raise PermissionError("Invalid trusted operator configuration")
    paths = {key:Path(value) for key,value in operator["artifact_paths"].items()}
    gate = evaluate_scientific_gate_bundle(Path(operator["trust_root_path"]),Path(operator["bundle_path"]),
        scope_path=Path(operator["scope_path"]),scope_sha256=operator["scope_sha256"],
        trust_root_sha256=operator["trust_root_sha256"],artifact_paths=paths,production_mode=True)
    if gate.get("phase_3_eligible") is not True:
        raise PermissionError(f"Scientific Gate blocked: {gate.get('blockers')}")
    return paths, gate, hashlib.sha256(raw_operator).hexdigest()


def cohort_clocks(paths, gate):
    clocks, truth = {}, {}
    for video, entry in gate["canonical_media"].items():
        ticks, end, scale = timeline(paths[f"timeline:{video}"],entry["timeline_sha256"],entry["source_sha256"])
        clocks[video] = sorted(ticks),end,scale
        if video in gate["negative_windows_pts"] and gate["negative_windows_pts"][video] != [[min(ticks),end]]:
            raise PermissionError("This full-video evaluator requires accepted exposure over the entire negative source")
    for item in gate["positive_events"].values():
        truth.setdefault(item["video_id"],[]).append(item)
    return clocks, truth


TRACE_SCHEMA = "firewatch-native-event-trace-v1"
SAMPLING = "FIRST_NATIVE_FRAME_AT_OR_AFTER_ELAPSED_GRID"


def verify_trace(trace, plan, pins, split):
    if (plan["split"] != split or trace["split"] != split or trace.get("schema") != TRACE_SCHEMA
            or trace["checkpoint_sha256"] != pins["checkpoint:strategy_c"]
            or trace["config_sha256"] != pins["experiment_config"]
            or trace["event_plan_sha256"] != pins["event_plan"]
            or trace["sample_fps"] != plan["sample_fps"] or trace.get("sampling_policy") != SAMPLING):
        raise PermissionError("Trace, plan, capture configuration and checkpoint do not agree")


def score_variant(config, trace, paths, gate, plan, clocks, truth):
    size = str(config["imgsz"])
    if not 0 <= trace["capture_confidence"][size] <= config["conf"]:
        raise ValueError("Detector capture confidence excludes evaluated detections")
    capture = trace["captures"][size]
    for video, clip in capture.items():
        ticks, end, scale = clocks[video]
        if (clip["source_sha256"] != gate["canonical_media"][video]["source_sha256"]
                or clip["coverage_pts"] != [ticks[0],end] or clip["time_base"] != str(scale)
                or any(type(frame["ordinal"]) is not int
                       or not 0 <= frame["ordinal"] < len(ticks)
                       or ticks[frame["ordinal"]] != frame["pts"] for frame in clip["frames"])):
            raise ValueError("Trace source, coverage or frame ordinal differs from approved timeline")
    return emissions(config, capture, truth, plan, clocks)


def capture_authorized(paths, gate, split):
    """Capture only scope-bound clips. The caller must complete authorization first."""
    from src.detector import SharedFireSmokeDetector

    pins = gate["artifact_sha256"]
    plan = pinned_json(paths["event_plan"], pins["event_plan"], "EVENT_PLAN_PIN_MISMATCH")
    if plan["split"] != split:
        raise PermissionError("Capture plan split mismatch")
    cfg = pinned_json(paths["experiment_config"], pins["experiment_config"], "CAPTURE_CONFIG_PIN_MISMATCH")
    spec = cfg["native_trace_capture"]
    class_map = {int(key): value for key, value in spec["class_mapping"].items()}
    if (class_map != {0:"SMOKE", 1:"FIRE"} or spec["device"] == "auto"
            or not math.isfinite(spec["decode_timeout_sec"]) or spec["decode_timeout_sec"] <= 0):
        raise ValueError("Capture requires the D-Fire class map, an explicit device and bounded decode")
    clocks, _ = cohort_clocks(paths, gate)
    checkpoint = paths["checkpoint:strategy_c"].resolve(strict=True)
    confidence = spec["confidence_floor"]
    for config in plan["variants"].values():
        if not 0 <= confidence <= config["conf"] <= 1:
            raise ValueError("Capture floor does not cover the pinned confidence search space")
    sizes = sorted({config["imgsz"] for config in plan["variants"].values()})
    if not sizes or any(type(size) is not int or size <= 0 or size % 32 for size in sizes):
        raise ValueError("Invalid approved image sizes")
    detector = SharedFireSmokeDetector(str(checkpoint), conf_threshold=confidence, imgsz=sizes[0],
               iou_threshold=spec["nms_iou"], device=spec["device"],
               expected_sha256=pins["checkpoint:strategy_c"], expected_class_mapping=class_map)
    if not detector.model_loaded or detector.checkpoint_sha256 != pins["checkpoint:strategy_c"]:
        raise RuntimeError("Pinned detector failed to load")
    captures = {}
    for size in sizes:
        detector.imgsz = size
        clips = captures[str(size)] = {}
        for video, clock in sorted(clocks.items()):
            clip = capture_clip(paths[f"source:{video}"], gate["canonical_media"][video]["source_sha256"],
                                clock, plan["sample_fps"], frame_processor(detector, spec["bytetrack"]),
                                spec["decode_timeout_sec"])
            if clip["eof"] != "NORMAL_EOF":
                raise ValueError(f"{video}: {clip['eof']}; no full-duration trace was published")
            strata = plan.get("strata", {})
            clip.update(stratum=plan.get("video_strata", {}).get(video, "UNKNOWN"),
                        stratum_evidence_sha256=strata.get(video))
            clips[video] = clip
    if digest_file(checkpoint) != pins["checkpoint:strategy_c"]:
        raise ValueError("CHECKPOINT_CHANGED_DURING_CAPTURE")
    return dict(schema=TRACE_SCHEMA, split=split, run_id=uuid4().hex, captures=captures,
                checkpoint_sha256=pins["checkpoint:strategy_c"], config_sha256=pins["experiment_config"],
                event_plan_sha256=pins["event_plan"], sampling_policy=SAMPLING, sample_fps=plan["sample_fps"],
                capture_confidence={str(size): confidence for size in sizes}, class_mapping=class_map,
                scope_payload_sha256=gate["scope_payload_sha256"], permit_id=gate["permit_id"],
                device=detector.device, fp16=detector.use_half)


def write_result(output_path, output):
    payload = json.dumps(output, indent=2, allow_nan=False)
    with output_path.open("x", encoding="utf-8") as stream:
        stream.write(payload)
    return output


def load_or_capture_trace(paths, gate, plan, split, trace_output):
    pins = gate["artifact_sha256"]
    if trace_output is None:
        trace_pin = pins["event_frames"]
        trace = pinned_json(paths["event_frames"], trace_pin, "EVENT_TRACE_PIN_MISMATCH")
    else:
        if "event_frames" in pins:
            raise PermissionError("The signed scope requires the already pinned trace")
        trace = write_result(trace_output, capture_authorized(paths, gate, split))
        trace_pin = digest_file(trace_output)
    verify_trace(trace, plan, pins, split)
    return trace, trace_pin


def run(operator_path, output_path, action, *, trace_output=None):
    paths, gate, operator_digest = authorization(operator_path)
    if action == "capture":
        return write_result(output_path, capture_authorized(paths, gate, "validation"))
    pins = gate["artifact_sha256"]
    plan = pinned_json(paths["event_plan"], pins["event_plan"], "EVENT_PLAN_PIN_MISMATCH")
    trace, trace_pin = load_or_capture_trace(paths, gate, plan, "validation", trace_output)
    clocks, truth = cohort_clocks(paths, gate)
    variants = {}
    for name, config in plan["variants"].items():
        if action == "select-op" and config.get("stratum"):
            continue
        variants[name] = score_variant(config, trace, paths, gate, plan, clocks, truth)
    selected = None
    if action == "select-op":
        rule = plan["selection_rule"]
        if rule != {"min_far_reduction": .50, "max_event_recall_loss": .05, "max_mean_delay_sec": 10}:
            raise PermissionError("Selection rule differs from the Week 6 thresholds")
        selected = select_operating_point(variants, rule)
    output = dict(split="validation",action=action,variants=variants,operating_point_locked=selected is not None,
        selected=selected,selected_config=plan["variants"].get(selected),artifact_sha256=pins,
        operator_configuration_sha256=operator_digest,scope_payload_sha256=gate["scope_payload_sha256"],
        permit_id=gate["permit_id"],selection_rule=plan.get("selection_rule"),
        trace_sha256=trace_pin,input_kind="FULL_NATIVE_DECODE_TRACE")
    return write_result(output_path, output)


def plot_report(report, output):
    import matplotlib.pyplot as plt

    rows = [(name, side, values[side]["metrics"]) for name, values in report["variants"].items()
            for side in ("baseline","temporal") if values[side]["metrics"]["far_per_hour"] is not None
            and values[side]["metrics"]["mean_delay_sec"] is not None]
    fig, ax = plt.subplots()
    try:
        for name, side, metrics in rows:
            x,y = metrics["far_per_hour"],metrics["mean_delay_sec"]
            ax.scatter(x,y)
            ax.annotate(f"{name}/{side} ({metrics['event_recall']:.2f} recall)",(x,y),fontsize=7)
        if not rows:
            ax.text(.5, .5, "FAR or mean event delay undefined", ha="center", transform=ax.transAxes)
        ax.set(xlabel="False alarms/hour",ylabel="Mean event delay (s)",title=f"{report['split'].title()} FAR vs delay")
        fig.tight_layout()
        with output.open("xb") as stream:
            fig.savefig(stream, format="png")
    finally:
        plt.close(fig)


def plot(operator_path, report_path, report_pin, output):
    _, gate, _ = authorization(operator_path)
    report = pinned_json(report_path, report_pin, "EVENT_REPORT_PIN_MISMATCH")
    if report.get("scope_payload_sha256") != gate["scope_payload_sha256"] or report.get("artifact_sha256") != gate["artifact_sha256"]:
        raise PermissionError("Plot report does not match approved experiment inputs")
    plot_report(report, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture","select-op","ablation","evaluate","plot"))
    parser.add_argument("--operator-scope", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--trace-output", type=Path, help="Capture a fresh paired trace before scoring")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.operator_scope is None:
        parser.error("--operator-scope is required; a Gate JSON is insufficient")
    if args.action == "plot":
        if args.report is None or args.report_sha256 is None:
            parser.error("--report and --report-sha256 are required for plot")
        plot(args.operator_scope,args.report,args.report_sha256,args.output)
    else:
        run(args.operator_scope,args.output,args.action,trace_output=args.trace_output)


if __name__ == "__main__":
    main()

