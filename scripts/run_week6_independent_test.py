"""Run one locked Validation operating point on independently authorized Test sources."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_week6_event_validation import (
    authorization, capture_authorized, cohort_clocks, load_or_capture_trace, plot_report,
    score_variant, select_operating_point, write_result,
)
from src.scientific_gate_scope import evaluate_bound_scope, pinned_json
from src.trust_verifier import SHA256_RE, TrustVerifier


def check_independence(registry, validation_media, test_media):
    """Screen exact bytes and authority-certified physical source groups across splits."""
    source_splits, group_splits, by_split = {}, {}, {}
    for entry in registry["sources"]:
        split, video = entry["split"], entry["video_id"]
        source, group = entry["source_sha256"], entry["physical_source_group"]
        if (split not in {"train", "validation", "test"} or not video or not group
                or not SHA256_RE.fullmatch(source) or entry.get("provenance_verified") is not True):
            raise PermissionError("Unverified split registry entry")
        index = by_split.setdefault(split, {})
        if (video in index or source_splits.setdefault(source, split) != split
                or group_splits.setdefault(group, split) != split):
            raise PermissionError("Cross-split source or physical group overlap")
        index[video] = source
    if not by_split.get("train"):
        raise PermissionError("Split registry omits Train")
    expected_test = {video: info["source_sha256"] for video, info in test_media.items()}
    if by_split.get("test") != expected_test or len(set(expected_test.values())) != len(expected_test):
        raise PermissionError("Test cohort differs from the immutable split registry")
    if not all(by_split.get("validation", {}).get(video) == info["source_sha256"]
               for video, info in validation_media.items()):
        raise PermissionError("Validation scope differs from the split registry")


def locked_variant(lock, validation, validation_plan, test_plan):
    name = lock.get("selected")
    cfg = test_plan["variants"].get(name)
    rule = {"min_far_reduction": .50, "max_event_recall_loss": .05, "max_mean_delay_sec": 10}
    if (lock.get("split") != "validation" or lock.get("action") != "select-op"
            or lock.get("operating_point_locked") is not True or not name or cfg is None
            or lock.get("selection_rule") != rule or validation_plan.get("selection_rule") != rule
            or lock.get("scope_payload_sha256") != validation["scope_payload_sha256"]
            or lock.get("permit_id") != validation["permit_id"]
            or lock.get("artifact_sha256") != validation["artifact_sha256"]
            or set(test_plan["variants"]) != {name} or cfg.get("stratum") is not None
            or cfg != lock.get("selected_config") or cfg != validation_plan["variants"].get(name)
            or any(test_plan[key] != validation_plan[key] for key in ("sample_fps", "event_policy"))
            or select_operating_point(lock["variants"], rule) != name):
        raise PermissionError("Test requires the exact Validation lock, sampling and event policy")
    return name, cfg


def authorize_test(validation_operator, test_operator):
    val_paths, validation, _ = authorization(validation_operator)
    val_pins = validation["artifact_sha256"]
    val_plan = pinned_json(val_paths["event_plan"], val_pins["event_plan"], "VALIDATION_PLAN_PIN_MISMATCH")
    operator = json.loads(test_operator.read_bytes())
    if operator["schema"] != "firewatch-independent-test-operator-v1":
        raise PermissionError("Invalid independent Test operator configuration")
    root_path, scope_path = Path(operator["trust_root_path"]), Path(operator["scope_path"])
    root_pin = operator["trust_root_sha256"]
    if root_pin != json.loads(validation_operator.read_bytes())["trust_root_sha256"]:
        raise PermissionError("Validation and Test trust roots differ")
    verifier = TrustVerifier(pinned_json(root_path, root_pin, "TEST_TRUST_ROOT_PIN_MISMATCH"), production_mode=True)
    scope = pinned_json(scope_path, operator["scope_sha256"], "TEST_SCOPE_PIN_MISMATCH")
    signed = verifier.verify_signed_receipt(scope, allowed_roles=("project_owner",))
    if not signed.valid:
        raise PermissionError(signed.code)
    payload = scope["payload"]
    pins = payload["artifacts"]
    paths = {key: Path(value) for key, value in operator["artifact_paths"].items()}
    if (payload["split"] != "test" or payload.get("validation_scope_payload_sha256") != validation["scope_payload_sha256"]
            or any(pins[name] != val_pins[name] for name in
                   ("checkpoint:m0", "checkpoint:strategy_c", "experiment_config", "split_registry"))):
        raise PermissionError("Test checkpoint, registry or experiment configuration differs from Validation")
    # Only the signed plan/lock/registry are opened before authorization. No Test media or trace is read here.
    plan = pinned_json(paths["event_plan"], pins["event_plan"], "TEST_PLAN_PIN_MISMATCH")
    lock = pinned_json(paths["op_lock"], pins["op_lock"], "OP_LOCK_PIN_MISMATCH")
    name, cfg = locked_variant(lock, validation, val_plan, plan)
    if plan["split"] != "test":
        raise PermissionError("Independent runner requires a Test-only plan")
    registry = pinned_json(paths["split_registry"], pins["split_registry"], "SPLIT_REGISTRY_PIN_MISMATCH")
    check_independence(registry, validation["canonical_media"], payload["media"])
    gate = evaluate_bound_scope(root_path, Path(operator["bundle_path"]), scope_path=scope_path,
        scope_sha256=operator["scope_sha256"], trust_root_sha256=root_pin, artifact_paths=paths,
        production_mode=True, required_positive_events=1, required_exposure_sec=0,
        now_utc=datetime.now(timezone.utc), expected_split="test")
    if not gate["phase_3_eligible"]:
        raise PermissionError(f"Independent Test blocked: {gate['blockers']}")
    return paths, gate, plan, name, cfg


def run(validation_operator, test_operator, output, *, action="evaluate", report=None, report_pin=None, trace_output=None):
    paths, gate, plan, name, cfg = authorize_test(validation_operator, test_operator)
    pins = gate["artifact_sha256"]
    if action == "capture":
        return write_result(output, capture_authorized(paths, gate, "test"))
    if action == "plot":
        result = pinned_json(report, report_pin, "TEST_REPORT_PIN_MISMATCH")
        if (result.get("split") != "test" or result.get("scope_payload_sha256") != gate["scope_payload_sha256"]
                or result.get("artifact_sha256") != pins or set(result["variants"]) != {name}):
            raise PermissionError("Plot must use the independently scoped raw Test output")
        return plot_report(result, output)
    trace, trace_pin = load_or_capture_trace(paths, gate, plan, "test", trace_output)
    clocks, truth = cohort_clocks(paths, gate)
    result = score_variant(cfg, trace, paths, gate, plan, clocks, truth)
    return write_result(output, dict(split="test", action="evaluate", locked_variant=name, locked_config=cfg,
        scope_payload_sha256=gate["scope_payload_sha256"], permit_id=gate["permit_id"],
        artifact_sha256=pins, trace_sha256=trace_pin, variants={name: result}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "evaluate", "plot"))
    parser.add_argument("--validation-operator", type=Path, required=True)
    parser.add_argument("--test-operator", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--trace-output", type=Path, help="Capture the locked Test variant before scoring")
    args = parser.parse_args()
    if args.action == "plot" and (args.report is None or args.report_sha256 is None):
        parser.error("plot requires --report and --report-sha256")
    run(args.validation_operator, args.test_operator, args.output, action=args.action,
        report=args.report, report_pin=args.report_sha256, trace_output=args.trace_output)


if __name__ == "__main__":
    main()
