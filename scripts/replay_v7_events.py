"""Replay paired validation samples from a separately approved, frozen bundle."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import yaml

from scripts.plan_v7_runs import ROOT, build_plan
from scripts.run_week6_ablation import require_phase3_authorization, sha256_file
from scripts.validate_week6_gate import TARGET_POSITIVE_EVENTS, ValidationGateAuditor
from src.event_eval import Event, FrameDetection
from src.week6_event_metrics import Observation, compare_pipelines


def evaluate_scope(rows: list[dict], truth: list[Event], config: dict, protocol: dict) -> dict:
    """Evaluate a lighting stratum without dropping empty frames or unseen videos."""
    scope = config["lighting"]
    observations, raw, tracked = [], [], []
    coverage = {}
    for row in rows:
        if row["lighting"] not in ("day", "night") or row["split"] != "val":
            raise ValueError("Unreviewed lighting or invalid split")
        if scope not in ("all", row["lighting"]):
            continue
        obs = Observation(**row["observation"])
        observations.append(obs)
        if "common_coverage" in row:
            coverage[obs.video_id] = row["common_coverage"]
        previous = -1
        for frame in row["frames"]:
            t = frame["timestamp_sec"]
            if t <= previous:
                raise ValueError("Non-increasing timestamp")
            previous = t
            for stream, key in ((raw, "raw"), (tracked, "tracked")):
                stream.append(FrameDetection(obs.video_id, obs.camera_id, t, tuple(frame[key])))
    if not observations:
        raise ValueError("Empty stratum")
    ids = {o.video_id for o in observations}
    return compare_pipelines(observations, [e for e in truth if e.video_id in ids],
                             raw, tracked, config["detector"], protocol, common_coverage=coverage)


def replay(gate: Path, bundle: Path, expected: str, checkpoint: Path,
           output: Path, approved: bool) -> None:
    """Recheck live gate inputs and write one private diagnostic per frozen config."""
    require_phase3_authorization(gate, approved)
    data = bundle.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Bundle differs from approved digest")
    payload = json.loads(data)
    if payload["gate_sha256"] != sha256_file(gate):
        raise ValueError("Gate mismatch")
    plan = [p for p in build_plan() if p["week"] == 6]
    configs = [json.loads(p["config"]) for p in plan]
    digest = sha256_file(checkpoint)
    protocol_path = ROOT / "configs/experiments/week6_protocol.yaml"
    if (payload["checkpoint_sha256"] != digest or payload["protocol_sha256"] != sha256_file(protocol_path)
            or any(c["checkpoint_sha256"] != digest for c in configs)):
        raise ValueError("Checkpoint or protocol mismatch")
    files = {r["artifact"]: Path(r["path"]) for r in
             json.loads(gate.read_bytes())["provenance_gate"]["artifacts"]}
    output.mkdir(parents=True, exist_ok=False)
    auditor = ValidationGateAuditor(files["validation_gt_review_worksheet.csv"], files["events.jsonl"],
                                    files["validation_negative_review_manifest.csv"], files["split_manifest.csv"],
                                    files["far_exposure_reconciliation.json"], output / "audit")
    neg = auditor.audit_negative_videos()
    if (auditor.audit_positive_events()["status"] != "PASSED" or neg["status"] != "PASSED"
            or not auditor.audit_exposure_and_shortfall(neg)["meets_5h_criterion"]
            or auditor.audit_provenance()["status"] != "VALID"):
        raise PermissionError("Current audit blocked")
    with files["split_manifest.csv"].open(encoding="utf-8-sig") as stream:
        splits = {}
        for row in csv.DictReader(stream):
            splits.setdefault(row["video_id"].removeprefix("VN_"), set()).add(row["split"])
    events = files["events.jsonl"].read_text(encoding="utf8").splitlines()
    truth = []
    for spec in TARGET_POSITIVE_EVENTS.values():
        row = json.loads(events[spec["source_line"] - 1])
        vid = spec["video_id"]
        if (splits.get(vid) != {"val"} or row["video_id"].removeprefix("VN_") != vid
                or row["label"].upper() != spec["label"] or row["verification_status"] != "cross_verified"):
            raise PermissionError("GT or split mismatch")
        truth.append(Event(vid, row["camera_id"], spec["label"], row["start_sec"], row["end_sec"]))
    negatives = {r["video_id"]: r["duration_seconds"] for r in neg["records"]
                 if r.get("counted_for_gate", r.get("admissible_far")) is True}
    expected_ids = {e.video_id for e in truth} | set(negatives)
    protocol = yaml.safe_load(protocol_path.read_bytes())["temporal_verifier_parameters"]
    results = []
    sampling = None
    for p, config in zip(plan, configs):
        key = str(config["detector"]["imgsz"])
        samples = payload["by_imgsz"][key]
        signature = {s["observation"]["video_id"]: (s["observation"], s["lighting"], s.get("common_coverage"),
                     [frame["timestamp_sec"] for frame in s["frames"]]) for s in samples}
        if sampling is not None and signature != sampling:
            raise ValueError("Sampling or lighting changed across image sizes")
        sampling = signature
        observations = [Observation(**s["observation"]) for s in samples]
        if len(observations) != len(expected_ids) or {o.video_id for o in observations} != expected_ids:
            raise ValueError("Cohort mismatch")
        for obs in observations:
            if obs.video_id in negatives:
                membership = splits.get(obs.video_id.removeprefix("VN_"))
                # Negative-only videos may be present only in the audited manifest.
                if membership is not None and membership != {"val"}:
                    raise ValueError("Negative outside validation")
                if obs.kind != "negative" or obs.duration_sec != negatives[obs.video_id]:
                    raise ValueError("Exposure mismatch")
            elif obs.kind != "positive":
                raise ValueError("Invalid positive")
        results.append((p, evaluate_scope(samples, truth, config, protocol)))
    require_phase3_authorization(gate, approved)
    for p, result in results:
        path = output / p["output_dir"]
        path.mkdir(parents=True, exist_ok=False)
        with (path / "diagnostic.json").open("x", encoding="utf8") as stream:
            json.dump(dict(config=p["config"], bundle_sha256=expected, result=result,
                           official=False), stream, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("gate", "bundle", "checkpoint", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--approved-bundle-sha256", required=True)
    parser.add_argument("--phase3-approved", action="store_true")
    args = parser.parse_args()
    replay(args.gate, args.bundle, args.approved_bundle_sha256, args.checkpoint,
           args.output, args.phase3_approved)
