"""Build and verify pinned TensorRT 11 FP32 and strongly-typed FP16 engines in an isolated scratch directory."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import cv2
import numpy as np
import onnx
import tensorrt as trt
import torch
from ultralytics import YOLO

from scripts.week6.run_export_parity_and_bench import _compare_outputs, _decode_yolo_nms, _letterbox

TRT_TO_TORCH_DTYPE = {
    trt.DataType.FLOAT: torch.float32,
    trt.DataType.HALF: torch.float16,
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_fp16_onnx(ckpt, fp16_onnx_path):
    if not fp16_onnx_path.exists():
        pt_fp16 = copy.deepcopy(YOLO(str(ckpt)).model).eval().cuda().half()
        dummy = torch.zeros((1, 3, 640, 640), device="cuda", dtype=torch.float16)
        with torch.no_grad():
            torch.onnx.export(
                pt_fp16,
                dummy,
                str(fp16_onnx_path),
                opset_version=17,
                input_names=["images"],
                output_names=["output0"],
                do_constant_folding=True,
            )
    onnx_model = onnx.load(str(fp16_onnx_path))
    onnx.checker.check_model(onnx_model)
    return fp16_onnx_path


def build_or_load_engine(logger, onnx_bytes, engine_path, *, strongly_typed=False):
    if not engine_path.exists():
        builder = trt.Builder(logger)
        flags = (1 << int(trt.NetworkDefinitionCreationFlag.STRONGLY_TYPED)) if strongly_typed else 0
        network = builder.create_network(flags)
        parser = trt.OnnxParser(network, logger)
        if not parser.parse(onnx_bytes):
            raise RuntimeError("\n".join(str(parser.get_error(i)) for i in range(parser.num_errors)))
        config = builder.create_builder_config()
        if not strongly_typed:
            config.clear_flag(trt.BuilderFlag.TF32)
        config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, 1 << 30)
        binary = builder.build_serialized_network(network, config)
        if binary is None:
            raise RuntimeError(f"TensorRT did not build {'strongly-typed FP16' if strongly_typed else 'FP32'} engine.")
        with engine_path.open("xb") as stream:
            stream.write(bytes(binary))
    runtime = trt.Runtime(logger)
    engine = runtime.deserialize_cuda_engine(engine_path.read_bytes())
    if engine is None:
        raise RuntimeError(f"Failed to deserialize {engine_path}")
    return engine


def evaluate_engine(engine, engine_path, onnx_path, refs, frames_f32, *, fp16=False):
    inputs = [engine.get_tensor_name(i) for i in range(engine.num_io_tensors)
              if engine.get_tensor_mode(engine.get_tensor_name(i)) == trt.TensorIOMode.INPUT]
    outputs = [engine.get_tensor_name(i) for i in range(engine.num_io_tensors)
               if engine.get_tensor_mode(engine.get_tensor_name(i)) == trt.TensorIOMode.OUTPUT]
    input_name, = inputs
    detection_outputs = [n for n in outputs if tuple(engine.get_tensor_shape(n)) == (1, 6, 8400)]
    output_name, = detection_outputs
    assert tuple(engine.get_tensor_shape(input_name)) == (1, 3, 640, 640)

    expected_trt_dtype = trt.DataType.HALF if fp16 else trt.DataType.FLOAT
    in_trt_dtype = engine.get_tensor_dtype(input_name)
    out_trt_dtype = engine.get_tensor_dtype(output_name)
    assert in_trt_dtype == expected_trt_dtype and out_trt_dtype == expected_trt_dtype

    in_torch_dtype = TRT_TO_TORCH_DTYPE[in_trt_dtype]
    context = engine.create_execution_context()
    input_buffer = torch.empty((1, 3, 640, 640), device="cuda", dtype=in_torch_dtype)
    output_buffers = {
        name: torch.empty(
            tuple(engine.get_tensor_shape(name)),
            device="cuda",
            dtype=TRT_TO_TORCH_DTYPE[engine.get_tensor_dtype(name)],
        )
        for name in outputs
    }
    cuda_stream = torch.cuda.Stream()
    assert context.set_tensor_address(input_name, input_buffer.data_ptr())
    for name, buf in output_buffers.items():
        assert context.set_tensor_address(name, buf.data_ptr())

    device_frames = [torch.from_numpy(frame).to(device="cuda", dtype=in_torch_dtype) for frame in frames_f32]

    def infer(tensor):
        with torch.cuda.stream(cuda_stream):
            input_buffer.copy_(tensor, non_blocking=True)
        if not context.execute_async_v3(cuda_stream.cuda_stream):
            raise RuntimeError("TensorRT native inference failed.")

    candidates = []
    for tensor in device_frames:
        infer(tensor)
        cuda_stream.synchronize()
        candidates.append(output_buffers[output_name].float().cpu().numpy().copy())

    parity = _compare_outputs(refs, candidates)
    nms_matched = bool(
        parity["reference_detections"] > 0
        and parity["fully_matched_frames"] == parity["frames_tested"]
        and (parity["min_matched_iou"] or 0.0) >= 0.99
    )
    clean = nms_matched if fp16 else bool(parity["parity_pass_fp32"] and parity["reference_detections"])
    samples = []
    if clean:
        for i in range(6):
            infer(device_frames[i % len(device_frames)])
        cuda_stream.synchronize()
        for i in range(30):
            start = time.perf_counter()
            infer(device_frames[i % len(device_frames)])
            cuda_stream.synchronize()
            samples.append((time.perf_counter() - start) * 1000.0)
    return clean, {
        "precision": "FP16 (STRONGLY_TYPED TensorRT 11, IO FP16)" if fp16 else "FP32, TF32 disabled",
        "onnx_sha256": sha(onnx_path),
        "onnx_bytes": onnx_path.stat().st_size,
        "engine_sha256": sha(engine_path),
        "engine_bytes": engine_path.stat().st_size,
        "input_tensor": input_name,
        "input_dtype": str(in_trt_dtype),
        "detection_output_tensor": output_name,
        "detection_output_dtype": str(out_trt_dtype),
        "all_output_tensors": {n: list(engine.get_tensor_shape(n)) for n in outputs},
        "input_shape": [1, 3, 640, 640],
        "output_shape": [1, 6, 8400],
        "parity": {
            **parity,
            "detection_parity_pass_iou_0_99": nms_matched,
            "nms": [_decode_yolo_nms(x).tolist() for x in candidates],
        },
        "model_only_ms": samples,
        "model_only_p50_ms": float(np.percentile(samples, 50)) if samples else None,
        "model_only_p95_ms": float(np.percentile(samples, 95)) if samples else None,
        "benchmark_scope": "single-stream model-only on independent fixture; not RTSP" if samples else "BLOCKED_PARITY",
    }


def main(scratch, output):
    ckpt = Path("runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt")
    onnx_fp32 = Path(os.environ["TEMP"]) / "firewatch-week6-v3-20261216-ov-baseline/m0_fp32_b1_fresh.onnx"
    assert sha(ckpt) == "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6"
    assert sha(onnx_fp32) == "7866f0f6ea2c5c91c642f509604737a84df64eab218c8fe800952d95d88c8faf"
    assert torch.cuda.is_available()

    image = scratch / "flames-closeup.jpg"
    pixels = cv2.imread(str(image))
    assert pixels is not None
    frames = [_letterbox(frame) for frame in (pixels, np.ascontiguousarray(pixels[:, ::-1]))]
    torch.set_num_threads(1)
    model = YOLO(str(ckpt)).model.float().cpu().eval()
    with torch.inference_mode():
        refs = [model(torch.from_numpy(frame))[0].cpu().numpy() for frame in frames]

    logger = trt.Logger(trt.Logger.WARNING)
    fp32_plan = scratch / "m0_independent_fixture_fp32.plan"
    fp32_engine = build_or_load_engine(logger, onnx_fp32.read_bytes(), fp32_plan, strongly_typed=False)
    fp32_ok, fp32_res = evaluate_engine(fp32_engine, fp32_plan, onnx_fp32, refs, frames, fp16=False)

    onnx_fp16 = export_fp16_onnx(ckpt, scratch / "m0_fp16_b1_fresh.onnx")
    fp16_plan = scratch / "m0_independent_fixture_fp16_strongly_typed.plan"
    fp16_engine = build_or_load_engine(logger, onnx_fp16.read_bytes(), fp16_plan, strongly_typed=True)
    fp16_ok, fp16_res = evaluate_engine(fp16_engine, fp16_plan, onnx_fp16, refs, frames, fp16=True)

    receipt = {
        "backend": "TensorRT native CUDA Python API",
        "version": trt.__version__,
        "gpu": torch.cuda.get_device_name(0),
        "isolation_notice": "Installed in %TEMP% scratch target only; .venv and repository dependencies were not modified.",
        "trt11_api_note": "TensorRT 11.2.1.2 removed legacy weak-typed BuilderFlag.FP16; FP16 engine built via NetworkDefinitionCreationFlag.STRONGLY_TYPED from validated FP16 ONNX opset 17.",
        "checkpoint_sha256": sha(ckpt),
        "onnx_fp32_sha256": sha(onnx_fp32),
        "onnx_fp16_sha256": sha(onnx_fp16),
        "fixture_sha256": sha(image),
        "reference_nms": [_decode_yolo_nms(x).tolist() for x in refs],
        "fp32_no_tf32": fp32_res,
        "fp16_strongly_typed": fp16_res,
    }
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "version": receipt["version"],
        "gpu": receipt["gpu"],
        "fp32_parity_pass": fp32_res["parity"]["parity_pass_fp32"],
        "fp32_coord_max_abs_diff": fp32_res["parity"]["coord_max_abs_diff"],
        "fp32_score_max_abs_diff": fp32_res["parity"]["score_max_abs_diff"],
        "fp32_p50_ms": fp32_res["model_only_p50_ms"],
        "fp32_p95_ms": fp32_res["model_only_p95_ms"],
        "fp16_detection_parity_pass": fp16_res["parity"]["detection_parity_pass_iou_0_99"],
        "fp16_min_matched_iou": fp16_res["parity"]["min_matched_iou"],
        "fp16_max_conf_delta": fp16_res["parity"]["max_conf_delta"],
        "fp16_coord_max_abs_diff": fp16_res["parity"]["coord_max_abs_diff"],
        "fp16_p50_ms": fp16_res["model_only_p50_ms"],
        "fp16_p95_ms": fp16_res["model_only_p95_ms"],
    }, indent=2))
    return 0 if (fp32_ok and fp16_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main(*map(Path, sys.argv[1:])))
