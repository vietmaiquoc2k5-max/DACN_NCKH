"""Verify the archived Week 6 M0 ONNX graphs on native CUDA before AVI replay."""
import argparse
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import torch
from ultralytics import YOLO

from scripts.week6.run_export_parity_and_bench import (
    BENCH_VIDEOS, PARITY_VIDEOS, ROOT, _bench_batched_async, _compare_outputs,
    _decode_yolo_nms, _sample_frames, _sha256_file,
)


CHECKPOINT = ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
ARCHIVE = ROOT / "reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/ort_cuda_parity.json"


def cuda_session(ort, model: Path, *, strict: bool, profile_path: Path | None = None):
    options = ort.SessionOptions()
    options.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
    if profile_path is not None:
        options.enable_profiling = True
        options.profile_file_prefix = str(profile_path)
    provider_options = {"use_tf32": "0" if strict else "1"}
    session = ort.InferenceSession(str(model), sess_options=options,
                                   providers=[("CUDAExecutionProvider", provider_options)])
    session.disable_fallback()
    if session.get_providers()[:1] != ["CUDAExecutionProvider"]:
        raise RuntimeError("CUDA session did not initialize")
    effective = session.get_provider_options()["CUDAExecutionProvider"]
    if effective.get("use_tf32") != provider_options["use_tf32"]:
        raise RuntimeError("CUDA provider did not confirm the requested TF32 setting")
    return session, effective


def prediction_output(session) -> str:
    outputs = [output.name for output in session.get_outputs()
               if output.type == "tensor(float)" and len(output.shape) == 3
               and output.shape[1] == 6 and output.shape[2] == 8400]
    if len(outputs) != 1:
        raise ValueError("Expected one FP32 detection head with shape [batch, 6, 8400]")
    return outputs[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--onnx-dir", required=True, type=Path, help="Directory containing the archived B1 and B4 ONNX graphs")
    parser.add_argument("--output", required=True, type=Path, help="New JSON receipt")
    parser.add_argument("--benchmark", action="store_true", help="Replay four AVIs after strict parity passes on both graphs")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output receipt already exists")
    if os.name == "nt":
        dll_directory = os.add_dll_directory(str(Path(torch.__file__).parent / "lib"))
    else:
        dll_directory = None
    try:
        return verify(args)
    finally:
        if dll_directory is not None:
            dll_directory.close()


def verify(args: argparse.Namespace) -> int:
    import onnxruntime as ort

    archived = json.loads(ARCHIVE.read_bytes())
    if _sha256_file(CHECKPOINT) != archived["checkpoint_sha256"]:
        raise ValueError("M0 checkpoint differs from the archived CUDA receipt")
    if "CUDAExecutionProvider" not in ort.get_available_providers():
        raise RuntimeError("CUDAExecutionProvider is unavailable")
    tensors, tensor_sha = _sample_frames([ROOT / path for path in PARITY_VIDEOS], per_video=12, imgsz=640)
    if len(tensors) != 48 or tensor_sha != archived["input_tensor_sha256"]:
        raise ValueError("Parity input fixture differs from the archived CUDA receipt")
    torch.set_num_threads(1)
    reference = YOLO(str(CHECKPOINT)).model.eval().float().cpu()
    with torch.inference_mode():
        expected = [reference(torch.from_numpy(tensor))[0].numpy() for tensor in tensors]

    report = {
        "checkpoint_sha256": archived["checkpoint_sha256"], "input_tensor_sha256": tensor_sha,
        "onnxruntime_version": ort.__version__, "torch_version": torch.__version__,
        "gpu": torch.cuda.get_device_name(0), "parity": {},
        "benchmark_scope": "four local AVI replays, not physical cameras", "benchmarks": [],
    }
    with tempfile.TemporaryDirectory(prefix="firewatch-cuda-profile-") as scratch:
        for batch in (1, 4):
            pin = archived["parity"][f"batch_{batch}"]
            graph = args.onnx_dir / f"m0_fp32_b{batch}_v6.onnx"
            if _sha256_file(graph) != pin["onnx_sha256"]:
                raise ValueError(f"B{batch} ONNX graph differs from the archived CUDA receipt")
            for strict in (False, True):
                mode = "strict_no_tf32" if strict else "default_tf32"
                session, effective = cuda_session(
                    ort, graph, strict=strict, profile_path=Path(scratch) / f"b{batch}_{mode}",
                )
                try:
                    input_name = session.get_inputs()[0].name
                    output_name = prediction_output(session)
                    actual = []
                    for index in range(0, len(tensors), batch):
                        inp = np.concatenate(tensors[index:index + batch], axis=0)
                        inferred, = session.run([output_name], {input_name: inp})
                        actual.extend(inferred[i:i + 1] for i in range(batch))
                finally:
                    profile_path = Path(session.end_profiling())
                    del session
                profile = json.loads(profile_path.read_bytes())
                providers = [
                    event.get("args", {}).get("provider") for event in profile
                    if event.get("cat") == "Node" and event.get("args", {}).get("provider")
                ]
                if set(providers) != {"CUDAExecutionProvider"}:
                    raise RuntimeError(f"B{batch} {mode} did not prove native CUDA node execution")
                comparison = _compare_outputs(expected, actual)
                failed_frames = []
                for idx, (ref, prediction) in enumerate(zip(expected, actual)):
                    frame = _compare_outputs([ref], [prediction])
                    if not frame["parity_pass_fp32"]:
                        failed_frames.append({
                            "fixture_sample_index": idx,
                            "video": PARITY_VIDEOS[idx // 12], "comparison": frame,
                            "reference_nms": _decode_yolo_nms(ref).tolist(),
                            "candidate_nms": _decode_yolo_nms(prediction).tolist(),
                        })
                report["parity"][f"batch_{batch}_{mode}"] = {
                    **comparison, "onnx_sha256": pin["onnx_sha256"], "provider_options": effective,
                    "native_node_count": len(providers), "profile_sha256": _sha256_file(profile_path),
                    "failed_frames": failed_frames,
                }

        strict_ok = all(report["parity"][f"batch_{batch}_strict_no_tf32"]["parity_pass_fp32"] for batch in (1, 4))
        if args.benchmark and strict_ok:
            graph = args.onnx_dir / "m0_fp32_b4_v6.onnx"
            session, options = cuda_session(ort, graph, strict=True)
            input_name = session.get_inputs()[0].name
            output_name = prediction_output(session)
            report["benchmark_provider_options"] = options
            report["benchmark_video_hashes"] = {path: _sha256_file(ROOT / path) for path in BENCH_VIDEOS}

            def postprocess(batch_output, indices):
                for index in indices:
                    _decode_yolo_nms(batch_output[index:index + 1])

            report["benchmarks"] = _bench_batched_async(
                lambda inp: session.run([output_name], {input_name: inp})[0],
                backend="onnxruntime_cuda_fp32_b4_strict_no_tf32", precision="FP32",
                mode="file_end_to_end_async", source_type="LOCAL_AVI_FILE_PLAYBACK",
                streams=4, videos=[ROOT / path for path in BENCH_VIDEOS], imgsz=640,
                duration_s=60, repeats=3, warmup_iters=3, fast_blob=True, postprocess=postprocess,
            )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    if not strict_ok or any(row["slowest_stream_fps"] < 15 for row in report["benchmarks"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
