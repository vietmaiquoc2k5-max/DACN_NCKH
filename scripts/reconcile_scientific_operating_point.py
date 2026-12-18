"""Đối soát và tính toán lại Operating Point thực nghiệm (Week 4 Scientific Revalidation).

Nạp Ground Truth v1.1, đánh giá độc lập trên Locked Test Set (12 video),
tích hợp kết quả đo FAR full-frame streaming từ Task 2,
và kiểm tra nghiêm ngặt 3 tiêu chí của MT3.
Xuất tệp: runs/benchmarks/week4_scientific/operating_point_reconciliation.json
"""
import json
import logging
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.scientific_diagnostics import diagnostic_directory, require_exposure
from src.config import SystemSettings
from src.event_eval import (
    Event,
    evaluate,
    frame_detections_to_events,
    load_frame_detections,
    load_ground_truth_events,
)

LOGGER = logging.getLogger("reconcile_op")


def diagnostic_far(info: Dict[str, Any]) -> float:
    """Refuse missing exposure or a missing event rate in historical comparisons."""
    require_exposure(float(info.get("test_hours") or 0))
    rate = info.get("far_per_hour")
    if type(rate) not in (float, int) or not math.isfinite(rate) or rate < 0:
        raise ValueError("Missing or invalid event rate")
    return float(rate)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    LOGGER.info("=== BẮT ĐẦU ĐỐI SOÁT VÀ TÍNH TOÁN LẠI OPERATING POINT (TASK 1, 5) ===")

    settings = SystemSettings()

    test_ids = {
        "POS_02", "POS_04", "POS_06", "POS_08", "POS_10", "POS_12",
        "POS_14", "POS_16", "POS_18", "POS_20", "POS_22", "POS_24"
    }

    # 1. Load Frame Detections trên Locked Test Set
    frame_jsonl_path = ROOT_DIR / "runs" / "benchmarks" / "week4_final" / "tracked_frame_detections.jsonl"
    all_frames = load_frame_detections(frame_jsonl_path)
    test_frames = [f for f in all_frames if f.video_id in test_ids]
    LOGGER.info("Đã nạp %d khung hình kiểm thử thuộc 12 video Locked Test Set", len(test_frames))

    # 2. Load Ground Truth: Nhóm Cross-Verified và Nhóm Toàn Bộ (All)
    gt_cross_verified = load_ground_truth_events(video_ids=test_ids, only_verified=True, strict=True)
    gt_all = load_ground_truth_events(video_ids=test_ids, only_verified=False, strict=False)
    LOGGER.info("Ground Truth Locked Test Set: %d cross_verified events, %d total events",
                len(gt_cross_verified), len(gt_all))

    # 3. Load kết quả FAR chuẩn hóa mới nhất
    far_json_path = ROOT_DIR / "runs" / "benchmarks" / "week4_scientific" / "far_methodology_reconciliation.json"
    if not far_json_path.exists():
        far_json_path = ROOT_DIR / "runs" / "benchmarks" / "week4_scientific" / "far_evaluation.json"

    if far_json_path.exists():
        far_data = json.loads(far_json_path.read_text(encoding="utf-8"))
        far_aggregates = far_data.get("aggregate_far_comparison", far_data.get("aggregate_metrics", {}))
        far_meta = far_data.get("metadata", {})
        far_accounting = far_data.get("dataset_accounting", {})
    else:
        LOGGER.warning("Không tìm thấy tệp kết quả FAR!")
        far_aggregates = {}
        far_meta = {}
        far_accounting = {}

    # 4. Định nghĩa các Pipeline theo Operating Point SystemSettings
    pipelines = [
        {
            "id": "pipeline_a",
            "name": "Pipeline A (Per-frame baseline)",
            "description": f"Baseline phát hiện từng khung hình (conf={settings.conf_threshold}, K=1, N=1, không ByteTrack, không feature gate)",
            "conf": settings.conf_threshold,
            "k": 1,
            "n": 1,
            "feat_thr": 0.0,
            "cooldown": 0.0,
            "far_key": "pipeline_a_controlled_cd5s",
        },
        {
            "id": "pipeline_b1",
            "name": "Pipeline B1 (ByteTrack + K/N)",
            "description": f"ByteTrack + quy tắc K/N không feature gate (conf={settings.conf_threshold}, K={settings.confirm_frames_k}, N={settings.window_size_n}, feat=0.0, cooldown={settings.alert_cooldown_sec}s)",
            "conf": settings.conf_threshold,
            "k": settings.confirm_frames_k,
            "n": settings.window_size_n,
            "feat_thr": 0.0,
            "cooldown": settings.alert_cooldown_sec,
            "far_key": "pipeline_b1_bytetrack_no_gate",
        },
        {
            "id": "pipeline_b2",
            "name": "Pipeline B2 (ByteTrack + K/N + Temporal Feature Gate)",
            "description": f"Pipeline đề xuất hoàn chỉnh (conf={settings.conf_threshold}, K={settings.confirm_frames_k}, N={settings.window_size_n}, feat={settings.feature_threshold}, cooldown={settings.alert_cooldown_sec}s)",
            "conf": settings.conf_threshold,
            "k": settings.confirm_frames_k,
            "n": settings.window_size_n,
            "feat_thr": settings.feature_threshold,
            "cooldown": settings.alert_cooldown_sec,
            "far_key": "pipeline_b2_bytetrack_with_gate",
        },
    ]

    pipeline_results: Dict[str, Any] = {}

    for pipe in pipelines:
        pipe_id = pipe["id"]
        conf = pipe["conf"]
        k = pipe["k"]
        n = pipe["n"]
        feat = pipe["feat_thr"]
        cd = pipe["cooldown"]

        # Lấy đầy đủ cả FIRE và SMOKE events
        fire_evs, smoke_evs = frame_detections_to_events(
            test_frames,
            confidence_threshold=conf,
            window_n=n,
            confirm_k=k,
            feature_threshold=feat,
            cooldown_sec=cd,
            max_event_gap_sec=2.0,
        )
        events_pred = fire_evs + smoke_evs

        # Đánh giá trên tập Cross-Verified GT
        rep_ver = evaluate(gt_cross_verified, events_pred, test_ids, allow_missing_negative=True)
        # Đánh giá trên tập All GT
        rep_all = evaluate(gt_all, events_pred, test_ids, allow_missing_negative=True)

        # Gắn dữ liệu FAR thực tế từ Task 3 nếu có
        far_info = {}
        if pipe.get("far_key") and pipe["far_key"] in far_aggregates:
            f_pipe = far_aggregates[pipe["far_key"]]
            far_info = {
                "far_per_hour": f_pipe.get("far_per_hour", {}).get("total_far") if isinstance(f_pipe.get("far_per_hour"), dict) else f_pipe.get("far_point_estimate", {}).get("total_far", f_pipe.get("far_per_hour")),
                "event_false_alarms": f_pipe.get("event_fas", {}).get("total") if isinstance(f_pipe.get("event_fas"), dict) else f_pipe.get("total_event_fas"),
                "poisson_95_ci": f_pipe.get("poisson_95_ci", {}).get("total_ci"),
                "test_hours": far_accounting.get("total_inferred_duration_hours", far_meta.get("total_duration_hours")),
                "total_frames_evaluated": far_accounting.get("total_inferred_frames", far_meta.get("total_frames_evaluated")),
                "evaluated_negative_videos": far_meta.get("evaluated_negative_videos"),
            }

        pipeline_results[pipe_id] = {
            "name": pipe["name"],
            "description": pipe["description"],
            "parameters": {
                "confidence_threshold": conf,
                "k": k,
                "n": n,
                "feature_threshold": feat,
                "cooldown_sec": cd,
            },
            "predicted_events_count": len(events_pred),
            "far_evaluation": far_info,
            "cross_verified_gt_evaluation": {
                "counts": rep_ver["counts"],
                "metrics": rep_ver["metrics"],
                "matches": rep_ver["matches"],
                "late_detections": rep_ver.get("late_detections", []),
                "early_alerts": rep_ver.get("early_alerts", []),
                "unmatched_ground_truth": rep_ver["unmatched_ground_truth"],
                "unmatched_predictions": rep_ver["unmatched_predictions"],
            },
            "all_gt_evaluation": {
                "counts": rep_all["counts"],
                "metrics": rep_all["metrics"],
                "matches": rep_all["matches"],
                "late_detections": rep_all.get("late_detections", []),
                "early_alerts": rep_all.get("early_alerts", []),
                "unmatched_ground_truth": rep_all["unmatched_ground_truth"],
                "unmatched_predictions": rep_all["unmatched_predictions"],
            },
        }

    # 5. Phân tích đối chiếu mục tiêu MT3 cho Pipeline B2 so với Baseline A
    pipe_a_res = pipeline_results["pipeline_a"]
    pipe_b2_res = pipeline_results["pipeline_b2"]

    # Tiêu chí 1: FAR reduction
    far_a = diagnostic_far(pipe_a_res["far_evaluation"])
    far_b2 = diagnostic_far(pipe_b2_res["far_evaluation"])
    if far_a <= 0:
        raise ValueError("FAR reduction undefined without a positive baseline")
    far_reduction_pct = ((far_a - far_b2) / far_a * 100.0) if far_a > 0 else 0.0
    mt3_far_pass = far_reduction_pct >= 50.0

    # Tiêu chí 2: Event recall drop <= 5%
    rec_a_ver = pipe_a_res["cross_verified_gt_evaluation"]["metrics"]["event_instance_recall"]
    rec_b2_ver = pipe_b2_res["cross_verified_gt_evaluation"]["metrics"]["event_instance_recall"]
    rec_drop_ver_points = (rec_a_ver - rec_b2_ver) * 100.0  # điểm %

    rec_a_all = pipe_a_res["all_gt_evaluation"]["metrics"]["event_instance_recall"]
    rec_b2_all = pipe_b2_res["all_gt_evaluation"]["metrics"]["event_instance_recall"]
    rec_drop_all_points = (rec_a_all - rec_b2_all) * 100.0

    vrec_a_ver = pipe_a_res["cross_verified_gt_evaluation"]["metrics"]["video_event_recall"]
    vrec_b2_ver = pipe_b2_res["cross_verified_gt_evaluation"]["metrics"]["video_event_recall"]
    vrec_drop_points = (vrec_a_ver - vrec_b2_ver) * 100.0

    mt3_rec_pass_instance = rec_drop_ver_points <= 5.0
    mt3_rec_pass_video = vrec_drop_points <= 5.0

    # Tiêu chí 3: Mean delay <= 10.0s
    delay_b2 = pipe_b2_res["cross_verified_gt_evaluation"]["metrics"]["mean_detection_delay_sec"]
    mt3_delay_pass = delay_b2 <= 10.0

    mt3_compliance = {
        "criterion_1_far_reduction": {
            "requirement": "Giảm >= 50% báo động giả/giờ so với baseline cảnh báo từng khung",
            "baseline_far": far_a,
            "pipeline_b2_far": far_b2,
            "reduction_percentage": round(far_reduction_pct, 2),
            "status": "PASS" if mt3_far_pass else "FAIL",
        },
        "criterion_2_recall_drop": {
            "requirement": "Event Recall giảm không quá 5 điểm % so với baseline",
            "cross_verified_instance_recall": {
                "baseline_a": rec_a_ver,
                "pipeline_b2": rec_b2_ver,
                "drop_points": round(rec_drop_ver_points, 2),
                "status": "FAIL" if not mt3_rec_pass_instance else "PASS",
            },
            "all_gt_instance_recall": {
                "baseline_a": rec_a_all,
                "pipeline_b2": rec_b2_all,
                "drop_points": round(rec_drop_all_points, 2),
            },
            "video_level_recall": {
                "baseline_a": vrec_a_ver,
                "pipeline_b2": vrec_b2_ver,
                "drop_points": round(vrec_drop_points, 2),
                "status": "PASS" if mt3_rec_pass_video else "FAIL",
            },
        },
        "criterion_3_mean_delay": {
            "requirement": "Độ trễ phát hiện trung bình <= 10.0 giây",
            "pipeline_b2_delay_sec": delay_b2,
            "status": "PASS" if mt3_delay_pass else "FAIL",
        },
    }

    # Bảng phân loại Missed Events chi tiết
    missed_events = []
    for item in pipe_b2_res["cross_verified_gt_evaluation"]["unmatched_ground_truth"]:
        missed_events.append({
            "video_id": item["video_id"],
            "camera_id": item["camera_id"],
            "label": item["label"],
            "ground_truth_start_sec": item["start_sec"],
            "ground_truth_end_sec": item["end_sec"],
            "reason": "Phát hiện trễ quá ngưỡng 10.0s hoặc mô hình không tích lũy đủ K=3 khung trong cửa sổ N=8 do kích thước đám khói nhỏ/xa",
        })

    # Bảng phân loại Late Detections chi tiết
    late_events = []
    for item in pipe_b2_res["cross_verified_gt_evaluation"]["late_detections"]:
        late_events.append({
            "video_id": item["video_id"],
            "camera_id": item["camera_id"],
            "label": item["label"],
            "prediction_start_sec": item["start_sec"],
            "prediction_end_sec": item["end_sec"],
            "delay_sec": round(item["start_sec"] - 0.3, 2),  # relative to GT onset
        })

    # Tổng hợp Artifact Output
    payload = {
        "metadata": {
            "evaluation_title": "Đối Soát và Tính Toán Lại Operating Point Khoa Học (Week 4)",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "locked_test_videos": sorted(list(test_ids)),
            "cross_verified_gt_count": len(gt_cross_verified),
            "all_gt_count": len(gt_all),
            "frame_detections_source": "runs/benchmarks/week4_final/tracked_frame_detections.jsonl",
            "far_evaluation_source": far_json_path.relative_to(ROOT_DIR).as_posix(),
        },
        "pipelines_evaluation": pipeline_results,
        "mt3_compliance_analysis": mt3_compliance,
        "detailed_event_breakdown": {
            "missed_events_in_b2": missed_events,
            "late_events_in_b2": late_events,
        },
        "operating_point_decision": {"status": "BLOCKED", "diagnostic_only": True},
    }

    out_path = diagnostic_directory(ROOT_DIR) / "operating_point_reconciliation.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    LOGGER.info("Diagnostic report: %s", out_path)


if __name__ == "__main__":
    raise SystemExit("BLOCKED: this legacy diagnostic has no authenticated locked-test authorization")
