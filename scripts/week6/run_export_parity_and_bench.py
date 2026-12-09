"""Fresh Week 6 Export, Numerical Parity, and 1/2/4-Camera Benchmark Runner.

Exports M0 (yolov8n_seed42/weights/best.pt) into a brand-new RUN_ID directory
without mutating historical checkpoints or receipts, verifies PyTorch vs ONNX
Runtime CPU vs OpenVINO CPU numerical and post-NMS detection parity (zero silent
fallback), records BLOCKED_ENVIRONMENT with explicit exit codes for unavailable
GPU backends (TensorRT FP16, ORT CUDA EP, OpenVINO GPU), and benchmarks 1/2/4
logical streams with synchronous, round-robin local decode and inference.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import psutil
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "configs/experiments/week6_protocol.yaml"
FILE_MODE = "file_decode_preprocess_infer"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PARITY_VIDEOS = [
    "datasets/test_videos/pos/posVideo1.868.avi",
    "datasets/test_videos/pos/posVideo10.869.avi",
    "datasets/test_videos/neg/negsVideo1.858.avi",
    "datasets/test_videos/neg/negsVideo10.1072.avi",
]

BENCH_VIDEOS = [
    "datasets/test_videos/neg/negsVideo1.858.avi",
    "datasets/test_videos/neg/negsVideo10.1072.avi",
    "datasets/test_videos/neg/negsVideo11.1073.avi",
    "datasets/test_videos/neg/negsVideo12.1074.avi",
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else "UNKNOWN"


def _gpu_snapshot() -> list[int] | None:
    try:
        result = subprocess.run(
            ["nvidia-smi", "--id=0", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return [int(value) for value in result.stdout.strip().split(",")]
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _letterbox(img: np.ndarray, size: int = 640) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(size / h, size / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    dh, dw = (size - nh) / 2.0, (size - nw) / 2.0
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    bordered = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    rgb = cv2.cvtColor(bordered, cv2.COLOR_BGR2RGB)
    chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32) / 255.0
    return np.ascontiguousarray(chw[None, ...])


def _sample_frames(video_paths: list[Path], per_video: int = 12, imgsz: int = 640) -> tuple[list[np.ndarray], str, list[dict]]:
    tensors: list[np.ndarray] = []
    sources = []
    hasher = hashlib.sha256()
    for vp in video_paths:
        with ExitStack() as stack:
            cap = cv2.VideoCapture(str(vp))
            stack.callback(cap.release)
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if not cap.isOpened() or total < per_video:
                raise ValueError(f"Insufficient source frames: {vp}")
            indices = [i * (total // per_video) for i in range(per_video)]
            for index in indices:
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, index):
                    raise ValueError(f"Cannot seek to {vp} frame {index}")
                ok, frame = cap.read()
                if not ok or frame is None or abs(cap.get(cv2.CAP_PROP_POS_FRAMES) - index - 1) >= 0.5:
                    raise ValueError(f"Cannot decode {vp} frame {index}")
                tensor = _letterbox(frame, imgsz)
                tensors.append(tensor)
                hasher.update(tensor.tobytes())
            sources.append({"path": str(vp.relative_to(ROOT)), "sha256": _sha256_file(vp), "frame_indices": indices})
    return tensors, hasher.hexdigest(), sources


def _box_iou(a: np.ndarray, b: np.ndarray) -> float:
    x1, y1 = max(float(a[0]), float(b[0])), max(float(a[1]), float(b[1]))
    x2, y2 = min(float(a[2]), float(b[2])), min(float(a[3]), float(b[3]))
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, float(a[2] - a[0])) * max(0.0, float(a[3] - a[1]))
    area_b = max(0.0, float(b[2] - b[0])) * max(0.0, float(b[3] - b[1]))
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _decode_yolo_nms(raw_np: np.ndarray, conf_thres: float = 0.35, iou_thres: float = 0.70, max_det: int = 25) -> np.ndarray:
    """Deterministic class-wise greedy NMS for YOLOv8 raw output [1, 4+nc, N]."""
    arr = raw_np[0]  # (4+nc, N)
    boxes_xywh = arr[:4].T  # (N, 4)
    scores = arr[4:].T  # (N, nc)
    cls_ids = np.argmax(scores, axis=1)
    confs = scores[np.arange(len(scores)), cls_ids]
    keep = confs >= conf_thres
    if not np.any(keep):
        return np.zeros((0, 6), dtype=np.float32)

    xywh = boxes_xywh[keep]
    confs = confs[keep]
    cls_ids = cls_ids[keep]
    x1 = xywh[:, 0] - xywh[:, 2] / 2.0
    y1 = xywh[:, 1] - xywh[:, 3] / 2.0
    x2 = xywh[:, 0] + xywh[:, 2] / 2.0
    y2 = xywh[:, 1] + xywh[:, 3] / 2.0
    dets = np.stack([x1, y1, x2, y2, confs, cls_ids.astype(np.float32)], axis=1)

    selected: list[np.ndarray] = []
    for cls_val in np.unique(cls_ids):
        sub = dets[dets[:, 5] == cls_val]
        order = np.argsort(-sub[:, 4])
        sub = sub[order]
        while len(sub) > 0:
            best = sub[0]
            selected.append(best)
            if len(sub) == 1:
                break
            rest = sub[1:]
            ious = np.array([_box_iou(best[:4], r[:4]) for r in rest], dtype=np.float32)
            sub = rest[ious < iou_thres]
    if not selected:
        return np.zeros((0, 6), dtype=np.float32)
    out = np.stack(selected, axis=0)
    out = out[np.argsort(-out[:, 4])][:max_det]
    return out


def _compare_outputs(ref_raws: list[np.ndarray], cand_raws: list[np.ndarray], conf: float = 0.35, iou_th: float = 0.70) -> dict[str, Any]:
    if not ref_raws or len(ref_raws) != len(cand_raws):
        raise ValueError("Parity requires equal nonempty output coverage")
    coord_max = 0.0
    score_max = 0.0
    ref_dets = cand_dets = matched_dets = full_frames = 0
    min_iou = 1.0
    max_conf_delta = 0.0

    for ref_np, cand_np in zip(ref_raws, cand_raws, strict=True):
        if (
            ref_np.shape != cand_np.shape or ref_np.ndim != 3 or ref_np.shape[:2] != (1, 6)
            or ref_np.shape[2] == 0 or ref_np.dtype != np.float32 or cand_np.dtype != np.float32
            or not np.isfinite(ref_np).all() or not np.isfinite(cand_np).all()
        ):
            raise ValueError("Parity requires finite FP32 [1, 6, N] outputs with identical shapes")
        diff = np.abs(ref_np - cand_np)
        coord_max = max(coord_max, float(diff[:, :4, :].max()))
        score_max = max(score_max, float(diff[:, 4:, :].max()))

        r_nms = _decode_yolo_nms(ref_np, conf_thres=conf, iou_thres=iou_th, max_det=25)
        c_nms = _decode_yolo_nms(cand_np, conf_thres=conf, iou_thres=iou_th, max_det=25)
        ref_dets += len(r_nms)
        cand_dets += len(c_nms)

        used: set[int] = set()
        frame_matched = 0
        for rd in r_nms:
            best_i = -1
            best_iou = 0.0
            for j, cd in enumerate(c_nms):
                if j in used or int(rd[5]) != int(cd[5]):
                    continue
                iou = _box_iou(rd[:4], cd[:4])
                if iou > best_iou:
                    best_iou = iou
                    best_i = j
            if best_i >= 0 and best_iou >= 0.99:
                used.add(best_i)
                frame_matched += 1
                min_iou = min(min_iou, best_iou)
                max_conf_delta = max(max_conf_delta, abs(float(rd[4]) - float(c_nms[best_i][4])))
        matched_dets += frame_matched
        if frame_matched == len(r_nms) == len(c_nms):
            full_frames += 1

    return {
        "frames_tested": len(ref_raws),
        "fully_matched_frames": full_frames,
        "reference_detections": ref_dets,
        "backend_detections": cand_dets,
        "matched_detections": matched_dets,
        "min_matched_iou": round(min_iou, 6) if matched_dets else None,
        "max_conf_delta": max_conf_delta,
        "coord_max_abs_diff": coord_max,
        "score_max_abs_diff": score_max,
        "parity_pass_fp32": (full_frames == len(ref_raws) and score_max <= 1e-3 and coord_max <= 1e-2),
    }


def _bench_callable(
    fn,
    *,
    backend: str,
    precision: str,
    mode: str,
    source_type: str,
    streams: int,
    videos: list[Path],
    imgsz: int,
    duration_s: float,
    repeats: int,
    warmup_iters: int,
) -> list[dict[str, Any]]:
    proc = psutil.Process(os.getpid())
    rows: list[dict[str, Any]] = []

    for rep in range(1, repeats + 1):
        caps = [cv2.VideoCapture(str(path)) for path in videos[:streams]] if mode == FILE_MODE else []
        totals = [int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) for cap in caps]
        if mode == FILE_MODE and (len(caps) != streams or not all(cap.isOpened() for cap in caps) or min(totals) <= 0):
            for cap in caps:
                cap.release()
            raise RuntimeError("All file sources must open with a known frame count")
        dummy = np.zeros((1, 3, imgsz, imgsz), dtype=np.float32)

        lat_ms: list[float] = []
        per_stream_counts = [0] * streams
        read_positions = [0] * streams
        rewinds = [0] * streams
        read_errors = 0
        is_cuda = "cuda" in backend
        try:
            for _ in range(warmup_iters):
                fn(dummy)
            if is_cuda:
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
            proc.cpu_percent(interval=None)
            psutil.cpu_percent(interval=None)
            t_start = time.perf_counter()
            while time.perf_counter() - t_start < duration_s and not read_errors:
                for s_idx in range(streams):
                    t0 = time.perf_counter()
                    inp = dummy
                    if caps:
                        cap = caps[s_idx]
                        if read_positions[s_idx] == totals[s_idx]:
                            if not cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                                read_errors += 1
                                break
                            rewinds[s_idx] += 1
                            read_positions[s_idx] = 0
                        ok, frame = cap.read()
                        if not ok or frame is None:
                            read_errors += 1
                            break
                        read_positions[s_idx] += 1
                        inp = _letterbox(frame, imgsz)
                    fn(inp)
                    if is_cuda:
                        torch.cuda.synchronize()
                    lat_ms.append((time.perf_counter() - t0) * 1000.0)
                    per_stream_counts[s_idx] += 1
            elapsed = time.perf_counter() - t_start
        finally:
            for cap in caps:
                cap.release()

        per_stream_fps = [round(c / elapsed, 3) for c in per_stream_counts]
        vram_mib = round(torch.cuda.max_memory_allocated() / (1024 ** 2), 2) if is_cuda else None
        sys_cpu_pct = round(psutil.cpu_percent(interval=None), 1)
        proc_cpu_pct = round(proc.cpu_percent(interval=None), 1)
        gpu_sample = _gpu_snapshot() if is_cuda else None

        rows.append({
            "backend": backend,
            "precision": precision,
            "mode": mode,
            "source_type": source_type,
            "imgsz": imgsz,
            "streams": streams,
            "batch_size": 1,
            "repeat": rep,
            "warmup_iters": warmup_iters,
            "elapsed_sec": round(elapsed, 3),
            "frames_processed": sum(per_stream_counts),
            "per_stream_frames_processed": per_stream_counts,
            "frames_acquired": sum(per_stream_counts) if caps else None,
            "source_frames_per_loop": totals if caps else None,
            "source_rewinds": rewinds if caps else None,
            "source_read_errors": read_errors if caps else None,
            "dropped_frames": 0 if caps and not read_errors else None,
            "queue_depth": None,
            "status": "MEASURED" if all(per_stream_counts) and not read_errors else "INCOMPLETE",
            "total_fps": round(sum(per_stream_counts) / elapsed, 3),
            "per_stream_fps": per_stream_fps,
            "slowest_stream_fps": min(per_stream_fps) if per_stream_fps else 0.0,
            "p50_ms": round(float(np.percentile(lat_ms, 50)), 3) if lat_ms else None,
            "p95_ms": round(float(np.percentile(lat_ms, 95)), 3) if lat_ms else None,
            "mean_ms": round(statistics.mean(lat_ms), 3) if lat_ms else None,
            "sys_cpu_pct": sys_cpu_pct,
            "proc_cpu_pct": proc_cpu_pct,
            "rss_mib": round(proc.memory_info().rss / (1024 ** 2), 1),
            "torch_peak_vram_mib": vram_mib,
            "gpu_util_pct_at_end": gpu_sample[0] if gpu_sample else None,
            "gpu_memory_mib_at_end": gpu_sample[1] if gpu_sample else None,
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fresh Week 6 Export, Parity, and 1/2/4-Cam Benchmark.")
    parser.add_argument("--run-id", default=f"week6_export_bench_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt")
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--export-receipt", type=Path, required=True)
    parser.add_argument("--bench-receipt", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--duration", type=float, default=6.0)
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args(argv)

    from ultralytics import YOLO

    args.work_dir = args.work_dir.resolve()
    args.checkpoint = args.checkpoint.resolve()
    if not np.isfinite(args.duration) or args.duration <= 0 or args.repeats < 1 or args.imgsz <= 0:
        parser.error("duration, repeats and imgsz must be positive")
    args.export_receipt = args.export_receipt.resolve()
    args.bench_receipt = args.bench_receipt.resolve()
    if args.export_receipt == args.bench_receipt or any(p.exists() for p in (args.export_receipt, args.bench_receipt)):
        parser.error("choose two distinct, new receipt paths")
    protocol_bytes = PROTOCOL.read_bytes()
    baseline = yaml.safe_load(protocol_bytes)["checkpoints"]["baseline_model"]
    ckpt_sha = _sha256_file(args.checkpoint)
    if ckpt_sha != baseline["sha256"]:
        parser.error("checkpoint SHA-256 does not match protocol baseline M0")
    args.work_dir.mkdir(parents=True, exist_ok=False)
    ckpt_copy = args.work_dir / "m0_copy.pt"
    shutil.copy2(args.checkpoint, ckpt_copy)
    if _sha256_file(ckpt_copy) != ckpt_sha:
        raise ValueError("Checkpoint copy hash mismatch")

    # Probe available runtimes without silent fallback
    has_onnx = importlib.util.find_spec("onnx") is not None
    has_ort = importlib.util.find_spec("onnxruntime") is not None
    has_ov = importlib.util.find_spec("openvino") is not None
    has_trt = importlib.util.find_spec("tensorrt") is not None

    ort_providers: list[str] = []
    ort_ver = None
    if has_ort:
        import onnxruntime as ort
        ort_ver = ort.__version__
        ort_providers = ort.get_available_providers()

    ov_devices: list[str] = []
    ov_ver = None
    if has_ov:
        import openvino as ov
        ov_ver = ov.__version__
        ov_devices = ov.Core().available_devices

    onnx_ver = None
    if has_onnx:
        import onnx
        onnx_ver = onnx.__version__

    # Load reference PyTorch model
    yolo_ref = YOLO(str(ckpt_copy))
    class_mapping = {int(k): str(v).lower() for k, v in yolo_ref.names.items()}
    if class_mapping != baseline["classes"]:
        raise ValueError("Checkpoint class mapping does not match the protocol")
    pt_model_cpu = yolo_ref.model.eval().float().cpu()

    parity_paths = [ROOT / p for p in PARITY_VIDEOS]
    parity_tensors, parity_input_sha, parity_sources = _sample_frames(parity_paths, per_video=12, imgsz=args.imgsz)

    ref_raws: list[np.ndarray] = []
    with torch.no_grad():
        for inp in parity_tensors:
            out = pt_model_cpu(torch.from_numpy(inp))
            raw = out[0] if isinstance(out, (tuple, list)) else out
            ref_raws.append(raw.cpu().numpy())
    raw_arrays = {"inputs": np.concatenate(parity_tensors), "pytorch_cpu_fp32": np.concatenate(ref_raws)}

    # 1. Fresh ONNX FP32 export & parity
    onnx_artifact: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ort_cpu_parity: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ort_sess = None

    if has_onnx and has_ort:
        import onnx
        import onnxruntime as ort

        onnx_path = args.work_dir / "m0_fp32_b1_fresh.onnx"
        dummy_pt = torch.zeros((1, 3, args.imgsz, args.imgsz), dtype=torch.float32)
        torch.onnx.export(
            pt_model_cpu,
            dummy_pt,
            str(onnx_path),
            opset_version=17,
            input_names=["images"],
            output_names=["output0"],
            do_constant_folding=True,
        )
        onnx_model = onnx.load(str(onnx_path))
        onnx.checker.check_model(onnx_model)
        onnx_sha = _sha256_file(onnx_path)

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = max(1, os.cpu_count() // 2 if os.cpu_count() else 4)
        ort_sess = ort.InferenceSession(str(onnx_path), sess_options=sess_opts, providers=["CPUExecutionProvider"])
        if ort_sess.get_providers() != ["CPUExecutionProvider"]:
            raise RuntimeError("ORT session did not honor exclusive CPU execution")
        in_name = ort_sess.get_inputs()[0].name
        out_name = ort_sess.get_outputs()[0].name

        ort_raws = [ort_sess.run([out_name], {in_name: inp})[0] for inp in parity_tensors]
        ort_cpu_parity = _compare_outputs(ref_raws, ort_raws)
        raw_arrays["onnxruntime_cpu_fp32"] = np.concatenate(ort_raws)
        ort_cpu_parity.update({
            "status": "PARITY_VERIFIED" if ort_cpu_parity["parity_pass_fp32"] else "PARITY_FAILED",
            "active_providers": ort_sess.get_providers(),
            "exit_code": 0 if ort_cpu_parity["parity_pass_fp32"] else 1,
        })
        onnx_artifact = {
            "status": "EXPORTED_AND_VERIFIED",
            "path": str(onnx_path),
            "sha256": onnx_sha,
            "size_bytes": onnx_path.stat().st_size,
            "opset": 17,
            "dtype": "float32",
            "shape_mode": "static",
            "input_shape": [1, 3, args.imgsz, args.imgsz],
            "output_shape": list(ort_raws[0].shape),
            "onnx_checker": "PASS",
            "exit_code": 0,
        }

    # 2. Fresh OpenVINO IR FP32 conversion & parity
    ov_artifact: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ov_cpu_parity: dict[str, Any] = {"status": "BLOCKED_ENVIRONMENT", "exit_code": 3}
    ov_compiled = None

    if has_ov and onnx_artifact.get("status") == "EXPORTED_AND_VERIFIED":
        import openvino as ov

        ov_xml = args.work_dir / "m0_fp32_b1_fresh.xml"
        ov_model = ov.convert_model(str(ROOT / onnx_artifact["path"]))
        ov.save_model(ov_model, str(ov_xml), compress_to_fp16=False)
        core = ov.Core()
        ov_read = core.read_model(str(ov_xml))
        ov_compiled = core.compile_model(ov_read, "CPU", {"INFERENCE_PRECISION_HINT": "f32"})
        execution_devices = ov_compiled.get_property("EXECUTION_DEVICES")
        if execution_devices != ["CPU"]:
            raise RuntimeError(f"OpenVINO did not honor exclusive CPU execution: {execution_devices}")
        ov_infer = ov_compiled.create_infer_request()

        ov_raws = []
        for inp in parity_tensors:
            res = ov_infer.infer({0: inp})
            ov_raws.append(np.asarray(next(iter(res.values()))).copy())

        ov_cpu_parity = _compare_outputs(ref_raws, ov_raws)
        raw_arrays["openvino_cpu_fp32"] = np.concatenate(ov_raws)
        ov_cpu_parity.update({
            "status": "PARITY_VERIFIED" if ov_cpu_parity["parity_pass_fp32"] else "PARITY_FAILED",
            "execution_device": "CPU",
            "available_devices": ov_devices,
            "exit_code": 0 if ov_cpu_parity["parity_pass_fp32"] else 1,
        })
        ov_artifact = {
            "status": "EXPORTED_AND_VERIFIED",
            "xml_path": str(ov_xml),
            "xml_sha256": _sha256_file(ov_xml),
            "bin_sha256": _sha256_file(ov_xml.with_suffix(".bin")),
            "dtype": "float32",
            "shape_mode": "static",
            "input_shape": [1, 3, args.imgsz, args.imgsz],
            "output_shape": list(ov_raws[0].shape),
            "read_model": "PASS",
            "exit_code": 0,
        }

    # Explicit blocked GPU backends (NO silent fallback)
    blocked_backends = {
        "onnxruntime_cuda_ep": {
            "status": "BLOCKED_ENVIRONMENT" if "CUDAExecutionProvider" not in ort_providers else "AVAILABLE",
            "exit_code": 3 if "CUDAExecutionProvider" not in ort_providers else 0,
            "reason": f"Available ORT providers={ort_providers} (no CUDAExecutionProvider)",
        },
        "openvino_gpu": {
            "status": "BLOCKED_ENVIRONMENT" if "GPU" not in ov_devices else "AVAILABLE",
            "exit_code": 3 if "GPU" not in ov_devices else 0,
            "reason": f"OpenVINO available_devices={ov_devices} (no GPU device)",
        },
        "tensorrt_fp16": {
            "status": "BLOCKED_ENVIRONMENT" if not has_trt else "AVAILABLE",
            "exit_code": 3 if not has_trt else 0,
            "reason": "No module named 'tensorrt'; trtexec/nvcc unavailable on host" if not has_trt else "Available",
        },
    }

    raw_path = args.work_dir / "parity_outputs.npz"
    np.savez_compressed(raw_path, **raw_arrays)
    export_report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "command": [sys.executable, *sys.argv],
        "protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest(),
        "raw_comparison": {"path": str(raw_path), "sha256": _sha256_file(raw_path)},
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cudnn": torch.backends.cudnn.version(),
            "numpy": np.__version__,
            "cpu": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "cuda_available": torch.cuda.is_available(),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "opencv": cv2.__version__,
            "onnx": onnx_ver,
            "onnxruntime": ort_ver,
            "ort_providers": ort_providers,
            "openvino": ov_ver,
            "openvino_devices": ov_devices,
            "tensorrt": None if not has_trt else "installed",
        },
        "source_checkpoint": {
            "path": str(args.checkpoint),
            "sha256": ckpt_sha,
            "class_mapping": class_mapping,
        },
        "preprocessing": f"LetterBox({args.imgsz}x{args.imgsz}, auto=False, pad=114), BGR->RGB, NCHW, float32 / 255.0",
        "postprocessing": "Deterministic class-wise greedy NMS (conf=0.35, iou=0.70, max_det=25, nc=2)",
        "parity_sources": parity_sources,
        "parity_input_tensor_sha256": parity_input_sha,
        "exports": {
            "onnx_fp32_b1": onnx_artifact,
            "openvino_fp32_b1": ov_artifact,
        },
        "parity_results": {
            "onnxruntime_cpu_fp32": ort_cpu_parity,
            "openvino_cpu_fp32": ov_cpu_parity,
        },
        "blocked_backends": blocked_backends,
    }
    args.export_receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.export_receipt.open("x", encoding="utf-8") as receipt:
        json.dump(export_report, receipt, indent=2, ensure_ascii=False)

    # 3. Run model-only and local decode-to-inference benches.
    bench_paths = [ROOT / p for p in BENCH_VIDEOS]
    bench_video_hashes = {p: _sha256_file(ROOT / p) for p in BENCH_VIDEOS}
    bench_rows: list[dict[str, Any]] = []

    calls = []
    if torch.cuda.is_available():
        pt_cuda = YOLO(str(ckpt_copy)).model.eval().half().cuda()

        def _run_pt_cuda(inp: np.ndarray) -> None:
            with torch.no_grad():
                pt_cuda(torch.from_numpy(inp).to("cuda", dtype=torch.float16))

        calls.append((_run_pt_cuda, "pytorch_cuda_fp16", "FP16", 8))

    # PyTorch CPU FP32
    def _run_pt_cpu(inp: np.ndarray) -> None:
        with torch.no_grad():
            pt_model_cpu(torch.from_numpy(inp))

    calls.append((_run_pt_cpu, "pytorch_cpu_fp32", "FP32", 3))

    # ONNX Runtime CPU FP32 (1, 2, 4 streams)
    if ort_sess is not None:
        in_name = ort_sess.get_inputs()[0].name
        out_name = ort_sess.get_outputs()[0].name

        def _run_ort_cpu(inp: np.ndarray) -> None:
            ort_sess.run([out_name], {in_name: inp})

        calls.append((_run_ort_cpu, "onnxruntime_cpu_fp32", "FP32", 3))

    # OpenVINO CPU FP32 (1, 2, 4 streams)
    if ov_compiled is not None:
        ov_req = ov_compiled.create_infer_request()

        def _run_ov_cpu(inp: np.ndarray) -> None:
            ov_req.infer({0: inp})

        calls.append((_run_ov_cpu, "openvino_cpu_fp32", "FP32", 3))

    for fn, backend, precision, warmup in calls:
        for mode, source, counts in (
            ("model_only", "SYNTHETIC_TENSOR", [1]),
            (FILE_MODE, "LOCAL_AVI_FILE_PLAYBACK", [1, 2, 4]),
        ):
            for n_cam in counts:
                bench_rows.extend(_bench_callable(
                    fn, backend=backend, precision=precision, mode=mode,
                    source_type=source, streams=n_cam, videos=bench_paths, imgsz=args.imgsz,
                    duration_s=args.duration, repeats=args.repeats, warmup_iters=warmup,
                ))

    bench_report = {
        "run_id": args.run_id,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": export_report["git_sha"],
        "command": export_report["command"],
        "protocol_sha256": export_report["protocol_sha256"],
        "duration_target_sec": args.duration,
        "scope": {
            "schedule": "synchronous batch-1 round-robin",
            "file_stages": ["read", "letterbox", "raw detector inference"],
            "full_pipeline_acceptance": "UNMEASURED",
            "physical_rtsp_acceptance": "UNMEASURED",
        },
        "environment": export_report["environment"],
        "source_checkpoint": export_report["source_checkpoint"],
        "input_videos_sha256": bench_video_hashes,
        "blocked_backends": blocked_backends,
        "benchmarks": bench_rows,
    }
    args.bench_receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.bench_receipt.open("x", encoding="utf-8") as receipt:
        json.dump(bench_report, receipt, indent=2, ensure_ascii=False)
    print(f"Wrote export receipt -> {args.export_receipt}")
    print(f"Wrote bench receipt  -> {args.bench_receipt} ({len(bench_rows)} rows)")
    attempted = (ort_cpu_parity, ov_cpu_parity)
    if any(row["exit_code"] == 1 for row in attempted) or any(row["status"] != "MEASURED" for row in bench_rows):
        return 1
    return 0 if all(row["exit_code"] == 0 for row in attempted) else 3


if __name__ == "__main__":
    raise SystemExit(main())
