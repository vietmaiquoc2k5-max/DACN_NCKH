"""Replay the Week 6 V4 and V5 local AVI benchmark with pinned inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import types

import onnxruntime as ort
import openvino as ov
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts.week6 import run_export_parity_and_bench as current

V4 = "37fc9b38d6c05f6a2b948192380e1aa8d7fc1f2c"
SOURCE = "scripts/week6/run_export_parity_and_bench.py"


def load_reference():
    source = subprocess.check_output(["git", "show", f"{V4}:{SOURCE}"], cwd=ROOT)
    module = types.ModuleType("week6_v4")
    module.__file__ = str(ROOT / SOURCE)
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    return module, hashlib.sha256(source).hexdigest()


def ort_forward(path, threads):
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
    session.disable_fallback()
    if session.get_providers() != ["CPUExecutionProvider"]:
        raise RuntimeError("ORT CPU provider mismatch")
    name = session.get_inputs()[0].name
    return lambda batch: session.run(None, {name: batch})[0]


def ov_forward(path, config):
    compiled = ov.Core().compile_model(str(path), "CPU", config)
    if compiled.get_property("EXECUTION_DEVICES") != ["CPU"]:
        raise RuntimeError("OpenVINO CPU device mismatch")
    request = compiled.create_infer_request()
    return lambda batch: next(iter(request.infer({0: batch}).values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists")

    raw = Path(__file__).parent / "raw"
    prior = json.loads((raw / "v4_bench_receipt.json").read_text(encoding="utf-8"))
    exports = json.loads((raw / "export.json").read_text(encoding="utf-8"))
    checkpoint = ROOT / prior["source_checkpoint"]["path"]
    videos = {name: current._sha256_file(ROOT / name) for name in current.BENCH_VIDEOS}
    if videos != prior["input_videos_sha256"] or (
        current._sha256_file(checkpoint) != prior["source_checkpoint"]["sha256"]
        or exports["source_checkpoint"]["sha256"] != prior["source_checkpoint"]["sha256"]
    ):
        raise ValueError("Checkpoint or video SHA mismatch")
    onnx = exports["exports"]["onnx_fp32_b4"]
    irr = exports["exports"]["openvino_fp32_b4"]
    onnx_path, xml_path = ROOT / onnx["path"], ROOT / irr["xml_path"]
    for path, expected in (
        (onnx_path, onnx["sha256"]),
        (xml_path, irr["xml_sha256"]),
        (xml_path.with_suffix(".bin"), irr["bin_sha256"]),
    ):
        if current._sha256_file(path) != expected:
            raise ValueError(f"Export SHA mismatch: {path.name}")
    if not all(v["parity_pass_fp32"] for v in exports["parity_results"].values()):
        raise RuntimeError("Required CPU export parity failed")

    v4, v4_sha = load_reference()
    torch, cv2 = current.torch, current.cv2
    base_threads = max(1, (os.cpu_count() or 8) // 2)
    cv_threads = cv2.getNumThreads()
    receipt = {
        "run_id": args.run_id,
        "git_sha": current._git_sha(),
        "v4_source_sha256": v4_sha,
        "v5_source_sha256": current._sha256_file(ROOT / SOURCE),
        "checkpoint": prior["source_checkpoint"],
        "input_videos_sha256": videos,
        "export_receipt_sha256": current._sha256_file(raw / "export.json"),
        "environment": exports["environment"] | {
            "platform": platform.platform(), "processor": platform.processor(),
            "logical_cpu": os.cpu_count(), "torch_cpu_threads": torch.get_num_threads(),
        },
        "config": {
            "imgsz": 640, "streams": 4, "batch_size": 4, "duration_s": 5,
            "repeats": 3, "queue_maxsize": 2, "files": list(videos),
            "sampling": "consecutive frames starting at zero, rewind at EOF",
            "warmup": {"cuda": 8, "cpu": 3},
        },
    }
    common = dict(mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                  streams=4, videos=[ROOT / name for name in videos], imgsz=640,
                  duration_s=5, repeats=3, queue_maxsize=2)

    def nms(outputs, indices):
        for idx in indices:
            current._decode_yolo_nms(outputs[idx:idx + 1])

    ov_default = {"PERFORMANCE_HINT": "THROUGHPUT"}
    ort_base = ort_forward(onnx_path, base_threads)
    ov_base = ov_forward(xml_path, ov_default)
    failures = False
    with args.output.open("x", encoding="utf-8") as handle:
        def write(value):
            handle.write(json.dumps(value, allow_nan=False) + "\n")
            handle.flush()

        write({"receipt": receipt})

        def measure(engine, version, fn, settings, with_nms=False):
            nonlocal failures
            print(f"{engine} {version} {settings} nms={with_nms}", flush=True)
            implementation = v4 if version == "v4" else current
            kwargs = {"postprocess": nms} if with_nms else {}
            cuda = "cuda" in engine
            rows = implementation._bench_batched_async(
                fn, backend=engine, precision="FP16" if cuda else "FP32",
                warmup_iters=8 if cuda else 3, **common, **kwargs,
            )
            for row in rows:
                failures |= row.get("status", "COMPLETED") != "COMPLETED"
                write({"runner": version, "engine_config": settings,
                       "nms_enabled": with_nms, "metrics": row})

        if torch.cuda.is_available():
            model = YOLO(str(checkpoint)).model.eval().half().cuda()
            pinned = torch.empty((4, 3, 640, 640), dtype=torch.float32, pin_memory=True)

            def cuda_forward(batch):
                pinned.copy_(torch.from_numpy(batch))
                with torch.no_grad():
                    model(pinned.to("cuda", dtype=torch.float16, non_blocking=True))

            for version in ("v4", "v5"):
                measure("pytorch_cuda_fp16", version, cuda_forward, {"opencv_threads": cv_threads})

        for version in ("v4", "v5"):
            measure("onnxruntime_cpu_fp32", version, ort_base,
                    {"intra_op": base_threads, "inter_op": 1, "opencv_threads": cv_threads})
            measure("openvino_cpu_fp32", version, ov_base, ov_default | {"opencv_threads": cv_threads})

        measure("onnxruntime_cpu_fp32", "v5", ort_base,
                {"intra_op": base_threads, "inter_op": 1, "opencv_threads": cv_threads}, True)
        measure("openvino_cpu_fp32", "v5", ov_base, ov_default | {"opencv_threads": cv_threads}, True)
        del ort_base, ov_base
        cv2.setNumThreads(1)
        candidate_threads = max(1, base_threads // 2)
        ov_candidate = {"PERFORMANCE_HINT": "LATENCY", "NUM_STREAMS": 1,
                        "INFERENCE_NUM_THREADS": candidate_threads}
        measure("onnxruntime_cpu_fp32", "v5", ort_forward(onnx_path, candidate_threads),
                {"intra_op": candidate_threads, "inter_op": 1, "opencv_threads": 1}, True)
        measure("openvino_cpu_fp32", "v5", ov_forward(xml_path, ov_candidate),
                ov_candidate | {"opencv_threads": 1}, True)
    return int(failures)


if __name__ == "__main__":
    raise SystemExit(main())

