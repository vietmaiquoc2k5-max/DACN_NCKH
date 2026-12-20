"""Measure the pinned Week 6 native exports on consecutive frames from four AVI files."""

import argparse
import importlib.util
import inspect
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import time


EXPORT = Path("runs/week6_finalization/week6_final_20261130_115218_331_81ba629b")
VENDOR = Path("runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/blocker_unlock_20261129_cbb0ad36")


def load_harness(output):
    path = VENDOR / "export_benchmark.py"
    sys.path.insert(0, str((VENDOR / "export_deps").resolve()))
    argv, sys.argv = sys.argv, [str(path), str(output), "measure"]
    try:
        spec = importlib.util.spec_from_file_location("week6_pinned_benchmark", path)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
    finally:
        sys.argv = argv
    old.ONNX_PATH = EXPORT / "m0_fp32_b4.onnx"
    old.XML_PATH = EXPORT / "m0_fp32_b4.xml"
    old.BIN_PATH = EXPORT / "m0_fp32_b4.bin"
    return old


def attest_exports(old):
    receipt = json.loads((EXPORT / "model_exports.json").read_text(encoding="utf-8"))
    b12 = json.loads((EXPORT / "batch_exports.json").read_text(encoding="utf-8"))
    sha = old.original.sha256
    checkpoint = sha(old.original.CHECKPOINT)
    media = {str(p.relative_to(old.original.ROOT)): sha(p) for p in old.original.SOURCES}
    expected_hashes = dict(receipt["hashes"])
    for record in b12.values():
        expected_hashes.update(record["sha256"])
    actual_hashes = {name: sha(EXPORT / name) for name in expected_hashes}
    if (checkpoint != old.original.EXPECTED_SHA or checkpoint != receipt["checkpoint_sha256"]
            or media != receipt["sources"] or actual_hashes != expected_hashes
            or receipt["class_map"] != {"0": "SMOKE", "1": "FIRE"}):
        raise ValueError("Checkpoint, export, class map or media pin mismatch")
    model = old.onnx.load(old.ONNX_PATH)
    old.onnx.checker.check_model(model)
    shape = lambda x: [d.dim_value for d in x.type.tensor_type.shape.dim]
    if ([item.version for item in model.opset_import if not item.domain] != [17]
            or shape(model.graph.input[0]) != list(old.INPUT)
            or shape(model.graph.output[0]) != list(old.OUTPUT)
            or any(x.type.tensor_type.elem_type != old.onnx.TensorProto.FLOAT
                   for x in (model.graph.input[0], model.graph.output[0]))):
        raise ValueError("ONNX export shape/opset/type mismatch")
    graph = old.ov.Core().read_model(old.XML_PATH)
    if (list(graph.input().shape) != list(old.INPUT) or list(graph.output().shape) != list(old.OUTPUT)
            or graph.input().element_type != old.ov.Type.f32 or graph.output().element_type != old.ov.Type.f32):
        raise ValueError("OpenVINO export shape/type mismatch")
    paths = (EXPORT / "model_exports.json", EXPORT / "batch_exports.json",
             EXPORT / "cross_backend_parity.jsonl", EXPORT / "optimized_parity.json", Path(old.__file__),
             Path(old.original.__file__), Path(inspect.getsourcefile(old.original.Backend)))
    return dict(checkpoint=checkpoint, source_hashes=media, export_hashes=actual_hashes,
                evidence_sha256={str(p): sha(p) for p in paths}, reference_parity=receipt["parity"],
                input=list(old.INPUT), output=list(old.OUTPUT), dtype="FP32", onnx_opset=17,
                class_map=receipt["class_map"], letterbox="640 square, BGR->RGB, NCHW, /255",
                confidence=0.35, nms_iou=0.70)


def gpu_engine(old, backend):
    """Require the named accelerator. Refuse provider fallback for measurements."""
    class GpuEngine:
        half = False
        device = old.torch.device("cpu")
        names = {0: "SMOKE", 1: "FIRE"}

        def __init__(self):
            self.letterbox = old.Engine.make_letterbox()
            self.inputs = old.np.empty(old.INPUT, dtype=old.np.float32)
            self.outputs = old.np.empty(old.OUTPUT, dtype=old.np.float32)
            if backend == "ort":
                options = old.ort.SessionOptions()
                options.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
                self.compiled = old.ort.InferenceSession(
                    str(old.ONNX_PATH), sess_options=options, providers=["CUDAExecutionProvider"],
                )
                if self.compiled.get_providers()[0] != "CUDAExecutionProvider":
                    raise RuntimeError("CUDAExecutionProvider failed to initialize")
                self.compiled.disable_fallback()
            else:
                self.core = old.ov.Core()
                self.compiled = self.core.compile_model(
                    str(old.XML_PATH), "GPU", {"INFERENCE_PRECISION_HINT": "f32"},
                )
                devices = self.compiled.get_property("EXECUTION_DEVICES")
                if not devices or any(not name.startswith("GPU") for name in devices):
                    raise RuntimeError(f"Expected OpenVINO GPU execution: {devices}")
                self.request = self.compiled.create_infer_request()

        def forward(self):
            if backend == "ort":
                result, = self.compiled.run(None, {self.compiled.get_inputs()[0].name: self.inputs})
            else:
                result, = self.request.infer({0: self.inputs}).values()
            self.outputs[:] = result

        def postprocess(self, raw, frame, packed):
            return old.original.Backend.postprocess(self, raw, frame, packed)

    return GpuEngine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--backend", required=True, choices=("ort", "openvino"))
    parser.add_argument("--device", required=True, choices=("cpu", "gpu"))
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--seconds", type=float, default=12)
    parser.add_argument("--model-seconds", type=float, default=3)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--warmup", type=int, default=12)
    args = parser.parse_args()
    if min(args.threads, args.seconds, args.model_seconds, args.repeats, args.warmup) <= 0:
        parser.error("Use positive warmup, durations, repeats and threads")
    args.output.mkdir(parents=True, exist_ok=False)
    before = shutil.disk_usage(args.output).free
    old = load_harness(args.output)
    old.cv2.setNumThreads(1)
    old.torch.set_num_threads(1)
    state = attest_exports(old)
    providers = old.ort.get_available_providers()
    ov_devices = old.ov.Core().available_devices
    process = old.psutil.Process()
    snapshot = lambda: dict(rss_bytes=process.memory_info().rss, process_cpu_pct=process.cpu_percent(),
                            cpu_pct=old.psutil.cpu_percent(), ram_pct=old.psutil.virtual_memory().percent,
                            available_ram_bytes=old.psutil.virtual_memory().available)
    with (args.output / "native_profile.jsonl").open("x", encoding="utf-8") as handle:
        def write(**row):
            handle.write(json.dumps(row, allow_nan=False) + "\n")
            handle.flush()

        write(scope="metadata", **state, backend=args.backend, device=args.device,
              available_ort_providers=providers, available_ov_devices=ov_devices,
              environment=dict(python=sys.version, windows=platform.platform(), cpu=platform.processor(),
                               physical_cores=old.psutil.cpu_count(logical=False), logical_cores=old.psutil.cpu_count(),
                               torch=old.torch.__version__, opencv=old.cv2.__version__, onnx=old.onnx.__version__,
                               ort=old.ort.__version__, openvino=old.ov.__version__),
              seconds=args.seconds, model_seconds=args.model_seconds, repeats=args.repeats, warmup=args.warmup,
              runtime_cpu_threads=args.threads if args.device == "cpu" else None,
              execution="four consecutive local AVI streams, one frame/stream/round",
              ui_and_network_in_scope=False, disk_available_bytes=before, resources=snapshot())
        if args.device == "gpu":
            supported = ("CUDAExecutionProvider" in providers if args.backend == "ort"
                         else any(x.startswith("GPU") for x in ov_devices))
            if not supported:
                write(scope="BLOCKED", reason="Requested native GPU provider/device is unavailable")
                return 3
            engine = gpu_engine(old, args.backend)
        else:
            # A read-only inference run emits only small JSONL. Track memory and disk
            # directly here instead of applying the export harness's scratch budget.
            if before < 16 * 1024**2:
                write(scope="BLOCKED", reason="Insufficient scratch space for result logs")
                return 3
            engine = old.Engine(args.backend, args.threads)

        worker = old.original
        worker.VideoStream = old.VerifiedStream
        worker.Batch = old.NativeBatch
        batch = old.NativeBatch(engine, 4)
        for index, source in enumerate(worker.SOURCES):
            batch.pack(index, worker.first_frame(source))
        for _ in range(args.warmup):
            batch.infer()
        snapshot()
        start = time.perf_counter()
        latencies = []
        while time.perf_counter() - start < args.model_seconds:
            before_forward = time.perf_counter()
            batch.infer()
            latencies.append(worker.ms(before_forward))
        elapsed = time.perf_counter() - start
        write(scope="model_only_prepacked", aggregate_fps=4 * len(latencies) / elapsed,
              latency_ms=worker.statistics_ms(latencies), seconds=elapsed, resources=snapshot())
        for repeat in range(1, args.repeats + 1):
            snapshot()
            rows = worker.benchmark(engine, 4, args.seconds, args.warmup)
            write(scope="file_end_to_end", repeat=repeat, aggregate_fps=sum(r["fps"] for r in rows),
                  slowest_stream_fps=min(r["fps"] for r in rows), streams=rows,
                  application_backlog=0, network_queue_and_drop=None,
                  skipped_frames=sum(r["frame_skips"] for r in rows), resources=snapshot())
    return 0


if __name__ == "__main__":
    sys.exit(main())
