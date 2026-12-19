"""M0 native parity diagnostic. Never writes GT or produces scientific metrics."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import cv2
import numpy as np
import torch
import onnx
import onnxruntime as ort
import openvino as ov
import ultralytics
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent
VIDEOS = ["posVideo1.868.avi", "posVideo10.869.avi", "VN_NEG_08.mp4", "VN_NEG_11.mp4"]


def sha(path: Path) -> str:
    """Hash a model or source video without copying the whole file to RAM."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def paths(root: Path) -> list[Path]:
    """Locate historically used positive clips and local negative technical controls."""
    return [Path("FireSmokeLabeler/videos") / name if name.endswith(".avi")
            else root / "datasets/negative_videos" / name for name in VIDEOS]


# Frozen Week 6 preprocessing, NMS and comparison copied from
# 2d96ab620cf0a417c5ee8ae928328d849b44223a scripts/week6/run_export_parity_and_bench.py.
def _letterbox(img: np.ndarray, size: int = 640, *, fast_blob: bool = False) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(size / h, size / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    dh, dw = (size - nh) / 2.0, (size - nw) / 2.0
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    bordered = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    if fast_blob:
        return cv2.dnn.blobFromImage(bordered, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
    rgb = cv2.cvtColor(bordered, cv2.COLOR_BGR2RGB)
    chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32) / 255.0
    return np.ascontiguousarray(chw[None, ...])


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
    coord_max = 0.0
    score_max = 0.0
    ref_dets = cand_dets = matched_dets = full_frames = 0
    min_iou = 1.0
    max_conf_delta = 0.0
    shape_mismatch = False

    if len(ref_raws) != len(cand_raws):
        return {
            "frames_tested": len(ref_raws),
            "fully_matched_frames": 0,
            "reference_detections": 0,
            "backend_detections": 0,
            "matched_detections": 0,
            "min_matched_iou": None,
            "max_conf_delta": None,
            "coord_max_abs_diff": None,
            "score_max_abs_diff": None,
            "shape_mismatch": True,
            "parity_pass_fp32": False,
        }

    for ref_np, cand_np in zip(ref_raws, cand_raws):
        if ref_np.shape != cand_np.shape:
            shape_mismatch = True
            return {
                "frames_tested": len(ref_raws),
                "fully_matched_frames": full_frames,
                "reference_detections": ref_dets,
                "backend_detections": cand_dets,
                "matched_detections": matched_dets,
                "min_matched_iou": None,
                "max_conf_delta": None,
                "coord_max_abs_diff": None,
                "score_max_abs_diff": None,
                "shape_mismatch": True,
                "expected_shape": list(ref_np.shape),
                "actual_shape": list(cand_np.shape),
                "parity_pass_fp32": False,
            }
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

def compare(ref: list, candidate: list) -> dict:
    """Retain numerical outliers before NMS, including suppressed predictions."""
    if len(ref) != len(candidate) or not all(np.isfinite(x).all() for x in ref + candidate):
        raise ValueError("Missing or nonfinite output")
    result = _compare_outputs(ref, candidate)
    details = []
    for i, (a, b) in enumerate(zip(ref, candidate)):
        delta = np.abs(a - b)
        _, channel, anchor = map(int, np.unravel_index(delta[:, :4].argmax(), (1, 4, 8400)))
        details.append(dict(index=i, channel=channel, anchor=anchor,
                            reference=a[0, :, anchor].tolist(), candidate=b[0, :, anchor].tolist(),
                            max_coord=float(delta[:, :4].max()), max_score=float(delta[:, 4:].max()),
                            nms=_decode_yolo_nms(b).tolist(),
                            raw_sha256=hashlib.sha256(b.tobytes()).hexdigest()))
    result["samples"] = details
    return result


def cuda_run(graph: Path, frames: list, tf32: int, folder: Path, algo: str) -> tuple:
    """Reject CPU execution, inspect provider options and profile executed nodes."""
    options = ort.SessionOptions()
    options.enable_profiling = True
    options.profile_file_prefix = str(folder / f"cuda{tf32}_{algo}")
    options.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
    session = ort.InferenceSession(str(graph), sess_options=options, providers=[
        ("CUDAExecutionProvider", {"use_tf32": str(tf32), "cudnn_conv_algo_search": algo})])
    session.disable_fallback()
    try:
        settings = session.get_provider_options()["CUDAExecutionProvider"]
        if settings["use_tf32"] != str(tf32) or settings["cudnn_conv_algo_search"] != algo:
            raise RuntimeError("Provider override failed")
        raw = [session.run(["output0"], {"images": x})[0] for x in frames]
    finally:
        profile = Path(session.end_profiling())
    providers = [e["args"]["provider"] for e in json.loads(profile.read_bytes())
                 if e.get("args", {}).get("provider")]
    if set(providers) != {"CUDAExecutionProvider"}:
        raise RuntimeError("Unexpected provider")
    return raw, dict(node_count=len(providers), providers=sorted(set(providers)),
                     options=settings, profile_sha256=sha(profile))


@torch.inference_mode()
def main(root: Path, out: Path) -> None:
    """Export a fresh FP32 graph and measure each backend against one CPU reference."""
    out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(3)
    model = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    clips = paths(root)
    hashes = [sha(p) for p in clips]
    if sha(model) != "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6":
        raise ValueError("M0 checkpoint mismatch")
    if hashes != ["e82b782e63e7e8ac7223ba134f184b58007a694d11434a55e45a3992dece67d8",
                  "fc1b33b3fc231c52c36eaabde63fb7f33632715fd9cbd5a52f170cc8a60f7554",
                  "4969658c119976e53674cd89e64294cd32255b8921bdcd64b186e2bd4c385648",
                  "beea573ebb7a6a856bd40d772530e9bbc5842457c4ed64695793087fed42531c"]:
        raise ValueError("Clip hash mismatch")
    y = YOLO(str(model))
    if [y.names[i].lower() for i in (0, 1)] != ["smoke", "fire"]:
        raise ValueError("Class mapping mismatch")
    net = y.model.float().cpu().eval()
    frames, indices = [], []
    for clip in clips:
        cap = cv2.VideoCapture(str(clip))
        try:
            step = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) // 12)
            for index in range(12):
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, index * step):
                    raise ValueError("Seek failed")
                ok, bgr = cap.read()
                if not ok:
                    raise ValueError("Read failed")
                frames.append(_letterbox(bgr))
                indices.append(index * step)
        finally:
            cap.release()
    meta = dict(run=out.name, source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                torch=torch.__version__, opencv=cv2.__version__, gpu=torch.cuda.get_device_name(),
                ultralytics=ultralytics.__version__, numpy=np.__version__, onnx=onnx.__version__,
                openvino=ov.__version__, ort=ort.__version__, checkpoint=sha(model), classes=y.names,
                trt_bindings=bool(importlib.util.find_spec("tensorrt")), available=ort.get_available_providers(),
                clips=dict(zip(VIDEOS, hashes)), indices=indices, shape=list(frames[0].shape),
                tensor_sha256=hashlib.sha256(np.concatenate(frames).tobytes()).hexdigest(),
                sample19_sha256=hashlib.sha256(frames[19].tobytes()).hexdigest(), results={})
    reference = [net(torch.from_numpy(x))[0].numpy() for x in frames]
    graph = out / "m0.onnx"
    torch.onnx.export(net, torch.zeros_like(torch.from_numpy(frames[0])), str(graph),
                      input_names=["images"], output_names=["output0"], opset_version=17,
                      do_constant_folding=True, dynamo=False)
    onnx.checker.check_model(str(graph))
    meta["onnx_sha256"] = sha(graph)
    meta["head"] = list(reference[0].shape)

    def record(name: str, raw: list, **info: Any) -> None:
        archive = out / f"{name}.npy"
        np.save(archive, np.concatenate(raw))
        result = compare(reference, raw)
        result.update(info, archive_sha256=sha(archive), archive_bytes=archive.stat().st_size)
        meta["results"][name] = result
        print(name, result["coord_max_abs_diff"], result["score_max_abs_diff"],
              result["fully_matched_frames"], result["samples"][19]["max_coord"], flush=True)
        (out / "PARITY.json").write_text(json.dumps(meta, indent=2, allow_nan=False), encoding="utf8")

    record("pytorch", reference)
    core = ov.Core()
    xml = out / "m0.xml"
    ov.save_model(core.read_model(graph), xml, compress_to_fp16=False)
    compiled = core.compile_model(xml, "CPU", {"INFERENCE_PRECISION_HINT": "f32",
                                              "INFERENCE_NUM_THREADS": 4})
    devices = compiled.get_property("EXECUTION_DEVICES")
    if devices != ["CPU"]:
        raise RuntimeError(devices)
    record("openvino", [compiled([x])[compiled.output("output0")].copy() for x in frames],
           devices=devices, xml=sha(xml), weights=sha(xml.with_suffix(".bin")))
    for tf32, algo in [(1, "EXHAUSTIVE"), (0, "EXHAUSTIVE"), (0, "HEURISTIC"), (0, "DEFAULT")]:
        raw, info = cuda_run(graph, frames, tf32, out, algo)
        record(f"cuda_{tf32}_{algo}", raw, **info)
    half = net.cuda().half()
    record("torch_fp16_diagnostic", [half(torch.from_numpy(x).cuda().half())[0].float().cpu().numpy()
                                     for x in frames])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
