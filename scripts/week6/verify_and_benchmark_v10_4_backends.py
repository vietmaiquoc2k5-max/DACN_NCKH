"""V10.4 Native TensorRT Parity, CUDA Stream Stress, and 3x60s 4-Stream Benchmarks.

Executes against the REAL production classes in `src/detector_backends.py`:
- TensorRTNativeBatchBackend (FP32 static B4, FP32 dynamic B1..4 profile, FP16 STRONGLY_TYPED B4)
- OpenVINOSharedBatchBackend (FP32 B4)
- MicroBatchBackendScheduler (bounded queue, camera session generation, backpressure)

Hard gate: Benchmarks ONLY execute after native parity and 120-iteration CUDA stream
alternating-batch stress tests PASS 100%.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import onnx
import psutil
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("YOLO_CONFIG_DIR", os.environ.get("TEMP", str(ROOT / "temp_pytest")))

from ultralytics import YOLO

from src.detector_backends import (
    BackendStatus,
    BatchRequest,
    MicroBatchBackendScheduler,
    OpenVINOSharedBatchBackend,
    TensorRTNativeBatchBackend,
    compute_file_sha256,
    decode_and_nms_single,
    letterbox_bgr,
)

LOCKED_CHECKPOINT_REL = "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
LOCKED_CHECKPOINT_SHA256 = "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"

BENCH_VIDEOS_REL = [
    "datasets/test_videos/neg/negsVideo1.858.avi",
    "datasets/test_videos/neg/negsVideo10.1072.avi",
    "datasets/test_videos/neg/negsVideo11.1073.avi",
    "datasets/test_videos/neg/negsVideo12.1074.avi",
]

PARITY_POS_VIDEOS_REL = [
    "datasets/test_videos/pos/posVideo1.868.avi",
    "datasets/test_videos/pos/posVideo10.869.avi",
]

# Pre-locked parity thresholds (locked BEFORE running any inference)
PRELOCKED_PARITY_CRITERIA = {
    "fp32_vs_pytorch_fp32": {
        "raw_coord_max_abs_diff_px_le": 0.01,
        "raw_score_max_abs_diff_le": 0.001,
        "post_nms_min_matched_iou_ge": 0.995,
        "post_nms_max_conf_delta_le": 0.001,
        "unmatched_detections_eq": 0,
        "class_mapping_mismatch_eq": 0,
    },
    "fp16_strongly_typed_vs_pytorch_fp32": {
        "post_nms_min_matched_iou_ge": 0.980,
        "post_nms_max_conf_delta_le": 0.015,
        "unmatched_detections_eq": 0,
        "class_mapping_mismatch_eq": 0,
    },
    "partial_batch_vs_full_b4": {
        "post_nms_min_matched_iou_ge": 0.9999,
        "post_nms_max_conf_delta_le": 0.0001,
        "unmatched_detections_eq": 0,
    },
    "cuda_stream_alternating_stress": {
        "iterations": 120,
        "stale_negative_false_positives_eq": 0,
        "positive_slot_dropouts_eq": 0,
    },
}


def _git_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else "UNKNOWN"


def _box_iou(a: List[float], b: List[float]) -> float:
    xx1 = max(a[0], b[0])
    yy1 = max(a[1], b[1])
    xx2 = min(a[2], b[2])
    yy2 = min(a[3], b[3])
    inter = max(0.0, xx2 - xx1) * max(0.0, yy2 - yy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def _match_detections(
    ref_dets: List[Dict[str, Any]],
    cand_dets: List[Dict[str, Any]],
    iou_gate: float = 0.50,
) -> Dict[str, Any]:
    used_cand = set()
    matched = 0
    class_mismatches = 0
    min_iou = 1.0
    max_conf_delta = 0.0

    for r in ref_dets:
        best_j = -1
        best_iou = -1.0
        for j, c in enumerate(cand_dets):
            if j in used_cand:
                continue
            iou = _box_iou(r["bbox"], c["bbox"])
            if iou > best_iou:
                best_iou = iou
                best_j = j
        if best_j >= 0 and best_iou >= iou_gate:
            used_cand.add(best_j)
            matched += 1
            c = cand_dets[best_j]
            if int(r["class_id"]) != int(c["class_id"]) or r["class_name"] != c["class_name"]:
                class_mismatches += 1
            min_iou = min(min_iou, best_iou)
            max_conf_delta = max(max_conf_delta, abs(float(r["confidence"]) - float(c["confidence"])))

    unmatched_ref = len(ref_dets) - matched
    unmatched_cand = len(cand_dets) - len(used_cand)
    return {
        "ref_count": len(ref_dets),
        "cand_count": len(cand_dets),
        "matched_count": matched,
        "unmatched_total": unmatched_ref + unmatched_cand,
        "unmatched_ref": unmatched_ref,
        "unmatched_cand": unmatched_cand,
        "class_mismatches": class_mismatches,
        "min_matched_iou": round(float(min_iou), 6) if matched > 0 else 1.0,
        "max_conf_delta": round(float(max_conf_delta), 7),
    }


def _query_nvidia_smi() -> Tuple[float, float]:
    try:
        r = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if r.returncode == 0 and r.stdout.strip():
            first = r.stdout.strip().splitlines()[0]
            parts = [p.strip() for p in first.split(",")]
            return float(parts[0]), float(parts[1])
    except Exception:
        pass
    return 0.0, 0.0


def _ensure_artifacts(artifact_dir: Path, ckpt_path: Path) -> Dict[str, Any]:
    """Export or reuse verified ONNX, OpenVINO IR, and TensorRT engines + sidecar metadata."""
    import openvino as ov
    import tensorrt as trt

    artifact_dir.mkdir(parents=True, exist_ok=True)
    ckpt_sha = compute_file_sha256(ckpt_path)
    if ckpt_sha != LOCKED_CHECKPOINT_SHA256:
        raise RuntimeError(f"Checkpoint SHA-256 mismatch: {ckpt_sha} != {LOCKED_CHECKPOINT_SHA256}")

    gpu_name = torch.cuda.get_device_name(0)
    cc_major, cc_minor = torch.cuda.get_device_capability(0)
    cc_str = f"{cc_major}.{cc_minor}"
    trt_ver = str(trt.__version__)

    # 1. Static B4 FP32 ONNX
    onnx_fp32_b4 = artifact_dir / "m0_fp32_b4_seed42.onnx"
    if not onnx_fp32_b4.exists():
        pt_f32 = copy.deepcopy(YOLO(str(ckpt_path)).model).eval().cpu().float()
        dummy = torch.zeros((4, 3, 640, 640), dtype=torch.float32)
        with torch.no_grad():
            torch.onnx.export(
                pt_f32,
                dummy,
                str(onnx_fp32_b4),
                opset_version=17,
                input_names=["images"],
                output_names=["output0"],
                do_constant_folding=True,
            )
    onnx.checker.check_model(onnx.load(str(onnx_fp32_b4)))

    # 2. Dynamic Batch (1..4) FP32 ONNX
    onnx_fp32_dyn = artifact_dir / "m0_fp32_dyn_b1_4_seed42.onnx"
    if not onnx_fp32_dyn.exists():
        pt_f32 = copy.deepcopy(YOLO(str(ckpt_path)).model).eval().cpu().float()
        dummy = torch.zeros((1, 3, 640, 640), dtype=torch.float32)
        with torch.no_grad():
            torch.onnx.export(
                pt_f32,
                dummy,
                str(onnx_fp32_dyn),
                opset_version=17,
                input_names=["images"],
                output_names=["output0"],
                dynamic_axes={"images": {0: "batch"}, "output0": {0: "batch"}},
                do_constant_folding=True,
            )
    onnx.checker.check_model(onnx.load(str(onnx_fp32_dyn)))

    # 3. Static B4 FP16 ONNX (for TensorRT 11 STRONGLY_TYPED FP16)
    onnx_fp16_b4 = artifact_dir / "m0_fp16_b4_seed42.onnx"
    if not onnx_fp16_b4.exists():
        pt_f16 = copy.deepcopy(YOLO(str(ckpt_path)).model).eval().cuda().half()
        dummy16 = torch.zeros((4, 3, 640, 640), device="cuda", dtype=torch.float16)
        with torch.no_grad():
            torch.onnx.export(
                pt_f16,
                dummy16,
                str(onnx_fp16_b4),
                opset_version=17,
                input_names=["images"],
                output_names=["output0"],
                do_constant_folding=True,
            )
    onnx.checker.check_model(onnx.load(str(onnx_fp16_b4)))

    # 4. Static B4 FP32 OpenVINO IR
    ov_b4_xml = artifact_dir / "m0_fp32_b4_seed42.xml"
    if not ov_b4_xml.exists():
        ov_model = ov.convert_model(str(onnx_fp32_b4))
        ov.save_model(ov_model, str(ov_b4_xml), compress_to_fp16=False)

    logger = trt.Logger(trt.Logger.WARNING)

    def _build_trt_engine(
        onnx_file: Path,
        engine_file: Path,
        meta_file: Path,
        *,
        precision: str,
        strongly_typed: bool,
        dynamic_batch: bool,
    ) -> None:
        need_build = not engine_file.exists()
        if not need_build and meta_file.exists():
            try:
                m = json.loads(meta_file.read_text(encoding="utf-8"))
                if (
                    m.get("gpu_name") != gpu_name
                    or m.get("tensorrt_version") != trt_ver
                    or m.get("engine_sha256") != compute_file_sha256(engine_file)
                ):
                    need_build = True
            except Exception:
                need_build = True

        if need_build:
            builder = trt.Builder(logger)
            flags = (1 << int(trt.NetworkDefinitionCreationFlag.STRONGLY_TYPED)) if strongly_typed else 0
            network = builder.create_network(flags)
            parser = trt.OnnxParser(network, logger)
            if not parser.parse(onnx_file.read_bytes()):
                errs = "\n".join(str(parser.get_error(i)) for i in range(parser.num_errors))
                raise RuntimeError(f"ONNX parse error for {onnx_file}:\n{errs}")
            config = builder.create_builder_config()
            if not strongly_typed:
                config.clear_flag(trt.BuilderFlag.TF32)
            config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, 1 << 30)
            if dynamic_batch:
                profile = builder.create_optimization_profile()
                in_name = network.get_input(0).name
                profile.set_shape(in_name, (1, 3, 640, 640), (4, 3, 640, 640), (4, 3, 640, 640))
                config.add_optimization_profile(profile)
            serialized = builder.build_serialized_network(network, config)
            if serialized is None:
                raise RuntimeError(f"Failed to build TensorRT engine {engine_file}")
            engine_file.write_bytes(bytes(serialized))

        eng_sha = compute_file_sha256(engine_file)
        meta_obj = {
            "gpu_name": gpu_name,
            "cuda_compute_capability": cc_str,
            "tensorrt_version": trt_ver,
            "engine_sha256": eng_sha,
            "checkpoint_sha256": ckpt_sha,
            "precision": precision,
            "max_batch": 4,
            "imgsz": 640,
        }
        meta_file.write_text(json.dumps(meta_obj, indent=2) + "\n", encoding="utf-8")

    trt_fp32_b4 = artifact_dir / "m0_fp32_b4_seed42.engine"
    trt_fp32_b4_meta = artifact_dir / "m0_fp32_b4_seed42.engine.meta.json"
    _build_trt_engine(
        onnx_fp32_b4,
        trt_fp32_b4,
        trt_fp32_b4_meta,
        precision="fp32",
        strongly_typed=False,
        dynamic_batch=False,
    )

    trt_fp32_dyn = artifact_dir / "m0_fp32_dyn_b1_4_seed42.engine"
    trt_fp32_dyn_meta = artifact_dir / "m0_fp32_dyn_b1_4_seed42.engine.meta.json"
    _build_trt_engine(
        onnx_fp32_dyn,
        trt_fp32_dyn,
        trt_fp32_dyn_meta,
        precision="fp32_dyn",
        strongly_typed=False,
        dynamic_batch=True,
    )

    trt_fp16_b4 = artifact_dir / "m0_fp16_strongly_typed_b4_seed42.engine"
    trt_fp16_b4_meta = artifact_dir / "m0_fp16_strongly_typed_b4_seed42.engine.meta.json"
    _build_trt_engine(
        onnx_fp16_b4,
        trt_fp16_b4,
        trt_fp16_b4_meta,
        precision="fp16_strongly_typed",
        strongly_typed=True,
        dynamic_batch=False,
    )

    return {
        "ov_b4_xml": ov_b4_xml,
        "ov_b4_xml_sha256": compute_file_sha256(ov_b4_xml),
        "ov_b4_bin_sha256": compute_file_sha256(ov_b4_xml.with_suffix(".bin")),
        "trt_fp32_b4": trt_fp32_b4,
        "trt_fp32_b4_meta": trt_fp32_b4_meta,
        "trt_fp32_b4_sha256": compute_file_sha256(trt_fp32_b4),
        "trt_fp32_dyn": trt_fp32_dyn,
        "trt_fp32_dyn_meta": trt_fp32_dyn_meta,
        "trt_fp32_dyn_sha256": compute_file_sha256(trt_fp32_dyn),
        "trt_fp16_b4": trt_fp16_b4,
        "trt_fp16_b4_meta": trt_fp16_b4_meta,
        "trt_fp16_b4_sha256": compute_file_sha256(trt_fp16_b4),
        "onnx_fp32_b4_sha256": compute_file_sha256(onnx_fp32_b4),
        "onnx_fp32_dyn_sha256": compute_file_sha256(onnx_fp32_dyn),
        "onnx_fp16_b4_sha256": compute_file_sha256(onnx_fp16_b4),
    }


def _select_distinct_technical_fixtures(
    pt_model: torch.nn.Module,
) -> Tuple[List[np.ndarray], List[Dict[str, Any]]]:
    """Select 4 distinct technical fixture frames (3 non-empty positive views + 1 pure black negative)."""
    selected_pos: List[Tuple[np.ndarray, str]] = []
    for rel in PARITY_POS_VIDEOS_REL:
        vpath = ROOT / rel
        cap = cv2.VideoCapture(str(vpath))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        step = max(1, total // 15) if total > 0 else 5
        found = None
        for fidx in range(0, max(total, 60), step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            chw, meta = letterbox_bgr(frame, target_size=640)
            with torch.no_grad():
                out = pt_model(torch.from_numpy(chw[None, ...]).float())
                raw = (out[0] if isinstance(out, (tuple, list)) else out).cpu().numpy()[0]
            dets = decode_and_nms_single(raw, meta, conf_thresh=0.35, iou_thresh=0.70)
            if len(dets) >= 1:
                found = (frame, f"{rel}#frame_{fidx}")
                break
        cap.release()
        if found is None:
            raise RuntimeError(f"Could not find non-empty positive frame in {rel}")
        selected_pos.append(found)

    frame_cam0, src0 = selected_pos[0]
    frame_cam1 = np.ascontiguousarray(frame_cam0[:, ::-1, :])  # distinct flipped geometry
    frame_cam2 = np.zeros((480, 640, 3), dtype=np.uint8)  # pure black negative (0 detections)
    frame_cam3, src3 = selected_pos[1]

    frames = [frame_cam0, frame_cam1, frame_cam2, frame_cam3]
    sources = [src0, f"{src0}_hflip", "synthetic_black_480x640", src3]
    manifest = []
    for idx, (fr, s) in enumerate(zip(frames, sources)):
        manifest.append(
            {
                "camera_slot": f"cam_{idx}",
                "source": s,
                "shape_hwc": list(fr.shape),
                "frame_bytes_sha256": hashlib.sha256(np.ascontiguousarray(fr).tobytes()).hexdigest(),
            }
        )
    return frames, manifest


def run_native_parity_and_cuda_stress(
    ckpt_path: Path,
    arts: Dict[str, Any],
) -> Dict[str, Any]:
    """Task 1 & Task 3: Native PyTorch FP32 vs TensorRT FP32 (static & dyn) vs TensorRT FP16 vs OpenVINO."""
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False

    pt_model = copy.deepcopy(YOLO(str(ckpt_path)).model).eval().cpu().float()
    frames, fixture_manifest = _select_distinct_technical_fixtures(pt_model)

    chws_metas = [letterbox_bgr(f, target_size=640) for f in frames]
    chws = [cm[0] for cm in chws_metas]
    metas = [cm[1] for cm in chws_metas]
    batch4_np = np.stack(chws, axis=0)

    with torch.no_grad():
        pt_out = pt_model(torch.from_numpy(batch4_np).float())
        pt_raw_b4 = (pt_out[0] if isinstance(pt_out, (tuple, list)) else pt_out).cpu().numpy()

    pt_dets_b4 = [
        decode_and_nms_single(pt_raw_b4[i], metas[i], conf_thresh=0.35, iou_thresh=0.70)
        for i in range(4)
    ]
    # Sanity check: cam_0, cam_1, cam_3 have >=1 detections, cam_2 (black) has 0 detections
    assert len(pt_dets_b4[0]) >= 1 and len(pt_dets_b4[1]) >= 1 and len(pt_dets_b4[3]) >= 1
    assert len(pt_dets_b4[2]) == 0

    backends: Dict[str, Any] = {
        "tensorrt_fp32_static_b4": TensorRTNativeBatchBackend(
            arts["trt_fp32_b4"],
            arts["trt_fp32_b4_meta"],
            expected_checkpoint_sha256=LOCKED_CHECKPOINT_SHA256,
            require_checkpoint_binding=True,
        ),
        "tensorrt_fp32_dynamic_b1_4": TensorRTNativeBatchBackend(
            arts["trt_fp32_dyn"],
            arts["trt_fp32_dyn_meta"],
            expected_checkpoint_sha256=LOCKED_CHECKPOINT_SHA256,
            require_checkpoint_binding=True,
        ),
        "tensorrt_fp16_strongly_typed_b4": TensorRTNativeBatchBackend(
            arts["trt_fp16_b4"],
            arts["trt_fp16_b4_meta"],
            expected_checkpoint_sha256=LOCKED_CHECKPOINT_SHA256,
            require_checkpoint_binding=True,
        ),
        "openvino_cpu_fp32_shared_b4": OpenVINOSharedBatchBackend(
            arts["ov_b4_xml"],
            max_batch=4,
            imgsz=640,
            num_threads=4,
        ),
    }

    report: Dict[str, Any] = {
        "prelocked_criteria": PRELOCKED_PARITY_CRITERIA,
        "fixtures": fixture_manifest,
        "pytorch_reference_detections_per_slot": [len(d) for d in pt_dets_b4],
        "backends": {},
        "cuda_stream_stress": {},
        "all_pass": True,
    }

    batch_schedules = [
        ("b1_cam0", [0]),
        ("b1_cam2_neg", [2]),
        ("b2_mixed", [0, 2]),
        ("b2_distinct_pos", [3, 1]),
        ("b3_partial", [1, 2, 3]),
        ("b4_full", [0, 1, 2, 3]),
        ("b4_permuted", [2, 3, 0, 1]),
    ]

    try:
        for bname, backend in backends.items():
            is_fp16 = "fp16" in bname
            crit = (
                PRELOCKED_PARITY_CRITERIA["fp16_strongly_typed_vs_pytorch_fp32"]
                if is_fp16
                else PRELOCKED_PARITY_CRITERIA["fp32_vs_pytorch_fp32"]
            )
            raw_b4 = backend.infer_raw_tensor(batch4_np)
            raw_coord_diff = float(np.max(np.abs(pt_raw_b4[:, :4, :] - raw_b4[:, :4, :])))
            raw_score_diff = float(np.max(np.abs(pt_raw_b4[:, 4:, :] - raw_b4[:, 4:, :])))

            full_b4_dets = backend.infer_batch(frames, [0.35] * 4)

            schedule_results = {}
            worst_min_iou = 1.0
            worst_conf_delta = 0.0
            total_unmatched = 0
            total_cls_mismatch = 0
            partial_self_unmatched = 0
            partial_min_iou = 1.0
            partial_max_conf = 0.0

            for sname, idxs in batch_schedules:
                sub_frames = [frames[i] for i in idxs]
                out_dets = backend.infer_batch(sub_frames, [0.35] * len(idxs))
                assert len(out_dets) == len(idxs)
                slot_matches = []
                for local_k, orig_i in enumerate(idxs):
                    m_vs_pt = _match_detections(pt_dets_b4[orig_i], out_dets[local_k])
                    m_vs_b4 = _match_detections(full_b4_dets[orig_i], out_dets[local_k])
                    slot_matches.append({"camera_slot": f"cam_{orig_i}", "vs_pytorch": m_vs_pt, "vs_self_b4": m_vs_b4})
                    if m_vs_pt["matched_count"] > 0:
                        worst_min_iou = min(worst_min_iou, m_vs_pt["min_matched_iou"])
                    worst_conf_delta = max(worst_conf_delta, m_vs_pt["max_conf_delta"])
                    total_unmatched += m_vs_pt["unmatched_total"]
                    total_cls_mismatch += m_vs_pt["class_mismatches"]

                    partial_self_unmatched += m_vs_b4["unmatched_total"]
                    if m_vs_b4["matched_count"] > 0:
                        partial_min_iou = min(partial_min_iou, m_vs_b4["min_matched_iou"])
                    partial_max_conf = max(partial_max_conf, m_vs_b4["max_conf_delta"])
                schedule_results[sname] = slot_matches

            raw_ok = True
            if not is_fp16:
                raw_ok = (
                    raw_coord_diff <= crit["raw_coord_max_abs_diff_px_le"]
                    and raw_score_diff <= crit["raw_score_max_abs_diff_le"]
                )
            nms_ok = (
                total_unmatched == crit["unmatched_detections_eq"]
                and total_cls_mismatch == crit["class_mapping_mismatch_eq"]
                and worst_min_iou >= crit["post_nms_min_matched_iou_ge"]
                and worst_conf_delta <= crit["post_nms_max_conf_delta_le"]
            )
            partial_crit = PRELOCKED_PARITY_CRITERIA["partial_batch_vs_full_b4"]
            partial_ok = (
                partial_self_unmatched == partial_crit["unmatched_detections_eq"]
                and partial_min_iou >= partial_crit["post_nms_min_matched_iou_ge"]
                and partial_max_conf <= partial_crit["post_nms_max_conf_delta_le"]
            )
            backend_pass = bool(raw_ok and nms_ok and partial_ok)
            if not backend_pass:
                report["all_pass"] = False

            report["backends"][bname] = {
                "backend_name": backend.backend_name,
                "device_target": backend.device_target,
                "raw_coord_max_abs_diff_px": round(raw_coord_diff, 6),
                "raw_score_max_abs_diff": round(raw_score_diff, 7),
                "worst_min_matched_iou_vs_pytorch": round(worst_min_iou, 6),
                "worst_max_conf_delta_vs_pytorch": round(worst_conf_delta, 7),
                "total_unmatched_vs_pytorch": total_unmatched,
                "total_class_mismatches": total_cls_mismatch,
                "partial_vs_full_b4_min_iou": round(partial_min_iou, 6),
                "partial_vs_full_b4_max_conf_delta": round(partial_max_conf, 7),
                "partial_vs_full_b4_unmatched": partial_self_unmatched,
                "raw_parity_pass": raw_ok,
                "nms_parity_pass": nms_ok,
                "partial_batch_isolation_pass": partial_ok,
                "overall_pass": backend_pass,
                "schedules": schedule_results,
            }

        # Task 1: 120-iteration rapid alternating CUDA stream stress test on all 3 TensorRT backends
        iters = PRELOCKED_PARITY_CRITERIA["cuda_stream_alternating_stress"]["iterations"]
        for trt_key in (
            "tensorrt_fp32_static_b4",
            "tensorrt_fp32_dynamic_b1_4",
            "tensorrt_fp16_strongly_typed_b4",
        ):
            trt_b = backends[trt_key]
            stale_fp = 0
            pos_dropouts = 0
            for step in range(iters):
                mode = step % 4
                if mode == 0:
                    # Full B=4 positive
                    res = trt_b.infer_batch([frames[0], frames[1], frames[3], frames[0]], [0.35] * 4)
                    if any(len(r) == 0 for r in res):
                        pos_dropouts += 1
                elif mode == 1:
                    # Full B=4 pure black right after B=4 positive!
                    res = trt_b.infer_batch([frames[2], frames[2], frames[2], frames[2]], [0.35] * 4)
                    stale_fp += sum(len(r) for r in res)
                elif mode == 2:
                    # Partial B=1 pure black right after B=4!
                    res = trt_b.infer_batch([frames[2]], [0.35])
                    stale_fp += sum(len(r) for r in res)
                else:
                    # Mixed partial B=3 [black, pos0, black]
                    res = trt_b.infer_batch([frames[2], frames[0], frames[2]], [0.35] * 3)
                    stale_fp += len(res[0]) + len(res[2])
                    if len(res[1]) == 0:
                        pos_dropouts += 1
            stress_pass = stale_fp == 0 and pos_dropouts == 0
            if not stress_pass:
                report["all_pass"] = False
            report["cuda_stream_stress"][trt_key] = {
                "iterations": iters,
                "stale_negative_false_positives": stale_fp,
                "positive_slot_dropouts": pos_dropouts,
                "pass": stress_pass,
            }
    finally:
        for b in backends.values():
            b.close(timeout=5.0)

    return report


def _benchmark_4stream_scheduler(
    make_backend_fn,
    *,
    label: str,
    target_fps_per_stream: float,
    repeats: int = 3,
    duration_sec: float = 60.0,
    warmup_batches: int = 25,
    max_batch_wait_ms: float = 3.0,
    num_workers: int = 1,
    inflight_per_cam: int = 2,
) -> List[Dict[str, Any]]:
    """Run `repeats` x `duration_sec` 4-camera benchmark through real MicroBatchBackendScheduler."""
    videos = [ROOT / p for p in BENCH_VIDEOS_REL]
    for v in videos:
        if not v.exists():
            raise FileNotFoundError(f"Benchmark video missing: {v}")

    proc = psutil.Process(os.getpid())
    rows: List[Dict[str, Any]] = []

    backend = make_backend_fn()
    scheduler = MicroBatchBackendScheduler(
        backend,
        max_batch_wait_ms=max_batch_wait_ms,
        max_queue_size=32,
        overflow_policy="drop_oldest_per_camera",
        preprocess_on_submit=True,
        fast_letterbox=True,
        num_workers=num_workers,
    )
    try:
        # Warm-up before timed runs
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        for w in range(warmup_batches):
            res = scheduler.submit(BatchRequest(camera_id="warmup", frame_seq=w, frame_bgr=dummy))
            if res.status != BackendStatus.OK:
                raise RuntimeError(f"Warmup failed on {label}: {res}")
        if torch.cuda.is_available():
            torch.cuda.synchronize()

        for rep in range(1, repeats + 1):
            base_metrics = scheduler.get_metrics()
            stop_ev = threading.Event()
            start_barrier = threading.Barrier(5)
            per_cam_ok = [0, 0, 0, 0]
            per_cam_decode_err = [0, 0, 0, 0]
            per_cam_latencies: List[List[float]] = [[], [], [], []]
            gpu_samples: List[Tuple[float, float]] = []

            def cam_worker(cam_idx: int) -> None:
                from collections import deque as _deque

                cap = cv2.VideoCapture(str(videos[cam_idx]), cv2.CAP_FFMPEG)
                if not cap.isOpened():
                    per_cam_decode_err[cam_idx] += 1
                    start_barrier.wait()
                    return
                cam_id = f"cam_{cam_idx}"
                seq = 0
                inflight = _deque()
                start_barrier.wait()
                try:
                    while not stop_ev.is_set():
                        # Drain completed futures when pipeline depth per camera is reached
                        while len(inflight) >= inflight_per_cam:
                            done_item = inflight.popleft().result()
                            if done_item.status == BackendStatus.OK:
                                per_cam_ok[cam_idx] += 1
                                per_cam_latencies[cam_idx].append(done_item.latency_ms)

                        ok, frame = cap.read()
                        if not ok or frame is None:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            ok, frame = cap.read()
                            if not ok or frame is None:
                                per_cam_decode_err[cam_idx] += 1
                                break
                        seq += 1
                        fut = scheduler.submit_async(
                            BatchRequest(
                                camera_id=cam_id,
                                frame_seq=seq,
                                frame_bgr=frame,
                                conf_thresh=0.35,
                                iou_thresh=0.70,
                                timeout_sec=5.0,
                            )
                        )
                        inflight.append(fut)

                    while inflight:
                        done_item = inflight.popleft().result()
                        if done_item.status == BackendStatus.OK:
                            per_cam_ok[cam_idx] += 1
                            per_cam_latencies[cam_idx].append(done_item.latency_ms)
                finally:
                    cap.release()

            threads = [threading.Thread(target=cam_worker, args=(i,), daemon=True) for i in range(4)]
            for t in threads:
                t.start()

            psutil.cpu_percent(interval=None)
            proc.cpu_percent(interval=None)
            start_barrier.wait()
            t0 = time.perf_counter()
            next_sample = t0 + 2.0
            while True:
                now = time.perf_counter()
                if now - t0 >= duration_sec:
                    break
                if now >= next_sample:
                    if "tensorrt" in label:
                        gpu_samples.append(_query_nvidia_smi())
                    next_sample = now + 5.0
                time.sleep(min(0.2, max(0.01, (t0 + duration_sec) - now)))

            stop_ev.set()
            elapsed = time.perf_counter() - t0
            for t in threads:
                t.join(timeout=10.0)

            end_metrics = scheduler.get_metrics()
            sys_cpu = round(psutil.cpu_percent(interval=None), 1)
            proc_cpu = round(proc.cpu_percent(interval=None) / max(1, os.cpu_count() or 1), 1)
            rss_mib = round(proc.memory_info().rss / (1024 ** 2), 1)

            all_lats = [x for sub in per_cam_latencies for x in sub]
            all_lats.sort()
            p50_ms = round(all_lats[len(all_lats) // 2], 3) if all_lats else 0.0
            p95_ms = round(all_lats[min(len(all_lats) - 1, int(len(all_lats) * 0.95))], 3) if all_lats else 0.0

            stream_fps = [round(c / elapsed, 3) for c in per_cam_ok]
            slowest = min(stream_fps)
            total_fps = round(sum(per_cam_ok) / elapsed, 3)

            cpu_freq = psutil.cpu_freq()
            cpu_freq_mhz = round(float(cpu_freq.current), 1) if cpu_freq else 0.0
            gpu_util = round(statistics.mean(s[0] for s in gpu_samples), 1) if gpu_samples else 0.0
            vram_mib = round(max(s[1] for s in gpu_samples), 1) if gpu_samples else 0.0

            delta_overflow = end_metrics["queue_overflow_count"] - base_metrics["queue_overflow_count"]
            delta_dropped = end_metrics["dropped_frames_count"] - base_metrics["dropped_frames_count"]
            delta_timeout = end_metrics["timeout_total"] - base_metrics["timeout_total"]
            delta_cancel = end_metrics["cancelled_total"] - base_metrics["cancelled_total"]
            delta_err = end_metrics["error_count"] - base_metrics["error_count"]

            row = {
                "implementation": "src/detector_backends.py (V10.4 MicroBatchBackendScheduler)",
                "backend_label": label,
                "backend_name": backend.backend_name,
                "device_target": backend.device_target,
                "repeat": rep,
                "duration_sec": round(elapsed, 3),
                "frames_completed_ok": sum(per_cam_ok),
                "total_fps": total_fps,
                "stream_0_fps": stream_fps[0],
                "stream_1_fps": stream_fps[1],
                "stream_2_fps": stream_fps[2],
                "stream_3_fps": stream_fps[3],
                "slowest_stream_fps": slowest,
                "target_fps_per_stream": target_fps_per_stream,
                "meets_target": bool(slowest >= target_fps_per_stream and sum(per_cam_decode_err) == 0 and delta_err == 0),
                "latency_p50_ms": p50_ms,
                "latency_p95_ms": p95_ms,
                "high_water_queue_depth": end_metrics["high_water_queue_depth"],
                "queue_overflow_count": delta_overflow,
                "dropped_frames_count": delta_dropped,
                "timeout_count": delta_timeout,
                "cancelled_count": delta_cancel,
                "backend_error_count": delta_err,
                "decode_error_count": sum(per_cam_decode_err),
                "sys_cpu_pct": sys_cpu,
                "proc_cpu_norm_pct": proc_cpu,
                "cpu_freq_mhz": cpu_freq_mhz,
                "ram_rss_mib": rss_mib,
                "gpu_util_pct": gpu_util,
                "vram_used_mib": vram_mib,
            }
            print(
                f"[{label} rep={rep}] slowest={slowest:.3f} FPS/stream (streams={stream_fps}) "
                f"p50={p50_ms:.2f}ms p95={p95_ms:.2f}ms drops={delta_dropped} rss={rss_mib}MiB vram={vram_mib}MiB",
                flush=True,
            )
            rows.append(row)
    finally:
        scheduler.shutdown(timeout=10.0)

    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="V10.4 Native Parity + CUDA Stress + 3x60s Benchmarks")
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=Path(r"D:\FireWatch_Audit\v10_4_engines"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "reports/audits/week6/v10_4_native_verification_20261219/raw",
    )
    parser.add_argument("--duration-sec", type=float, default=60.0)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--parity-only", action="store_true")
    parser.add_argument(
        "--bench-mode",
        choices=["all", "cpu_only", "gpu_only"],
        default="all",
        help="Run CPU OpenVINO benchmark in an isolated non-CUDA process so CUDA context does not throttle laptop CPU TDP.",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = ROOT / LOCKED_CHECKPOINT_REL

    if args.bench_mode == "cpu_only":
        cv2.setNumThreads(1)
        torch.set_num_threads(1)
        ov_b4_xml = args.artifact_dir / "m0_fp32_b4_seed42.xml"
        if not ov_b4_xml.exists():
            raise FileNotFoundError(f"Expected cached OpenVINO B4 XML: {ov_b4_xml}")
        ov_threads = 12
        ov_streams = 4
        rows = _benchmark_4stream_scheduler(
            lambda: OpenVINOSharedBatchBackend(
                ov_b4_xml,
                max_batch=4,
                imgsz=640,
                num_threads=ov_threads,
                num_streams=ov_streams,
                performance_hint="THROUGHPUT",
                fast_letterbox=True,
            ),
            label="openvino_cpu_fp32_shared_b4",
            target_fps_per_stream=5.0,
            repeats=args.repeats,
            duration_sec=args.duration_sec,
            max_batch_wait_ms=25.0,
            num_workers=ov_streams,
            inflight_per_cam=ov_streams + 1,
        )
        out_f = args.output_dir / "V10_4_CPU_BENCHMARK_ROWS.json"
        out_f.write_text(
            json.dumps({"openvino_threads_used": ov_threads, "openvino_streams_used": ov_streams, "rows": rows}, indent=2)
            + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {out_f}", flush=True)
        return 0

    print("1) Preparing / verifying locked ONNX, OpenVINO B4, and TensorRT 11 engines...", flush=True)
    arts = _ensure_artifacts(args.artifact_dir, ckpt_path)

    print("2) Running Native TensorRT FP32/FP16 Parity & 120-batch CUDA Stream Stress...", flush=True)
    parity_report = run_native_parity_and_cuda_stress(ckpt_path, arts)
    parity_json_path = args.output_dir / "V10_4_NATIVE_TENSORRT_PARITY_AND_STREAM_SAFETY.json"
    parity_payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "gpu_name": torch.cuda.get_device_name(0),
            "cuda_capability": ".".join(map(str, torch.cuda.get_device_capability(0))),
            "tensorrt": __import__("tensorrt").__version__,
            "openvino": __import__("openvino").__version__,
        },
        "checkpoint": {
            "path": LOCKED_CHECKPOINT_REL,
            "sha256": LOCKED_CHECKPOINT_SHA256,
        },
        "artifact_sha256": {k: v for k, v in arts.items() if isinstance(v, str)},
        "parity_and_cuda_safety": parity_report,
    }
    parity_json_path.write_text(json.dumps(parity_payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {parity_json_path} (all_pass={parity_report['all_pass']})", flush=True)

    if not parity_report["all_pass"]:
        print("ERROR: Native parity or CUDA stream safety FAILED; aborting benchmarks!", flush=True)
        return 2

    if args.parity_only:
        return 0

    # Apply thread caps to prevent OpenCV/PyTorch CPU oversubscription during 4-stream benchmarks
    cv2.setNumThreads(1)
    torch.set_num_threads(1)

    print(
        f"3) Running NEW V10.4 Implementation 4-Stream Benchmarks ({args.repeats} x {args.duration_sec}s)...",
        flush=True,
    )
    all_bench_rows: List[Dict[str, Any]] = []

    # A. OpenVINO CPU 4-stream (3 x 60s, isolated non-CUDA subprocess so CUDA context does not throttle CPU TDP)
    ov_threads = 12
    cpu_sub_cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--bench-mode",
        "cpu_only",
        "--artifact-dir",
        str(args.artifact_dir),
        "--output-dir",
        str(args.output_dir),
        "--repeats",
        str(args.repeats),
        "--duration-sec",
        str(args.duration_sec),
    ]
    subprocess.run(cpu_sub_cmd, check=True)
    cpu_sub_data = json.loads((args.output_dir / "V10_4_CPU_BENCHMARK_ROWS.json").read_text(encoding="utf-8"))
    all_bench_rows.extend(cpu_sub_data["rows"])

    # B. TensorRT FP32 GPU 4-stream (3 x 60s)
    all_bench_rows.extend(
        _benchmark_4stream_scheduler(
            lambda: TensorRTNativeBatchBackend(
                arts["trt_fp32_b4"],
                arts["trt_fp32_b4_meta"],
                expected_checkpoint_sha256=LOCKED_CHECKPOINT_SHA256,
                require_checkpoint_binding=True,
                fast_letterbox=True,
            ),
            label="tensorrt_gpu_fp32_native_b4",
            target_fps_per_stream=15.0,
            repeats=args.repeats,
            duration_sec=args.duration_sec,
            max_batch_wait_ms=3.0,
        )
    )

    # C. TensorRT FP16 STRONGLY_TYPED GPU 4-stream (3 x 60s)
    all_bench_rows.extend(
        _benchmark_4stream_scheduler(
            lambda: TensorRTNativeBatchBackend(
                arts["trt_fp16_b4"],
                arts["trt_fp16_b4_meta"],
                expected_checkpoint_sha256=LOCKED_CHECKPOINT_SHA256,
                require_checkpoint_binding=True,
                fast_letterbox=True,
            ),
            label="tensorrt_gpu_fp16_strongly_typed_native_b4",
            target_fps_per_stream=15.0,
            repeats=args.repeats,
            duration_sec=args.duration_sec,
            max_batch_wait_ms=3.0,
        )
    )

    bench_json_path = args.output_dir / "V10_4_NEW_BACKEND_4STREAM_BENCHMARK.json"
    bench_payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "scope_notice": (
            "4-stream local AVI end-to-end detector+scheduler benchmark (live OpenCV decode + "
            "caller-thread LetterBox + MicroBatchBackendScheduler + native backend infer + NMS) "
            "measured directly on NEW V10.4 src/detector_backends.py implementation (3 repeats x 60s each). "
            "Does NOT inherit V10.0 FPS and is NOT full MT5 RTSP/Telegram/Dashboard system acceptance."
        ),
        "environment": parity_payload["environment"],
        "checkpoint": parity_payload["checkpoint"],
        "artifact_sha256": parity_payload["artifact_sha256"],
        "openvino_threads_used": ov_threads,
        "rows": all_bench_rows,
    }
    bench_json_path.write_text(json.dumps(bench_payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {bench_json_path} ({len(all_bench_rows)} rows)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
