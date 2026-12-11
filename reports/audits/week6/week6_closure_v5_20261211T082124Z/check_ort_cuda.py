"""Check M0 FP32 CUDA parity without ONNX Runtime's Python fallback."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts.week6 import run_export_parity_and_bench as bench
from ultralytics import YOLO
import onnxruntime as ort
from onnxruntime.capi import _pybind_state as native


def main(output: Path):
    available = ort.get_available_providers()
    if ort.__version__ != "1.20.2" or "CUDAExecutionProvider" not in available:
        raise RuntimeError("Expected the isolated ORT CUDA 1.20.2 runtime")
    folder = Path(__file__).resolve().parent
    reference = json.loads((folder / "raw/export.json").read_text())
    ckpt = ROOT / reference["source_checkpoint"]["path"]
    if bench._sha256_file(ckpt) != reference["source_checkpoint"]["sha256"]:
        raise ValueError("Checkpoint SHA mismatch")
    inputs, digest = bench._sample_frames(
        [ROOT / path for path in reference["parity_input_videos"]], per_video=12, imgsz=640,
    )
    if digest != reference["parity_input_tensor_sha256"]:
        raise ValueError("Parity tensor SHA mismatch")

    model = YOLO(str(ckpt)).model.eval().float().cpu()
    with bench.torch.no_grad():
        expected = []
        for tensor in inputs:
            raw = model(bench.torch.from_numpy(tensor))
            expected.append((raw[0] if isinstance(raw, (tuple, list)) else raw).cpu().numpy())

    result = {
        "run_id": folder.name + "_ort_cuda_1202",
        "git_sha": bench._git_sha(),
        "checkpoint_sha256": reference["source_checkpoint"]["sha256"],
        "input_tensor_sha256": digest,
        "onnxruntime": ort.__version__,
        "onnxruntime_module": str(Path(ort.__file__).resolve().relative_to(ROOT)),
        "providers_available": available,
        "reference_environment": reference["environment"],
        "parity": {},
    }
    for batch in (1, 4):
        artifact = reference["exports"][f"onnx_fp32_b{batch}"]
        path = ROOT / artifact["path"]
        if bench._sha256_file(path) != artifact["sha256"]:
            raise ValueError("ONNX artifact SHA mismatch")
        record = {"artifact_sha256": artifact["sha256"], "batch_size": batch}
        try:
            opts = ort.SessionOptions()
            opts.enable_profiling = True
            opts.profile_file_prefix = str(folder / "scratch" / f"ort_cuda_b{batch}")
            opts.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
            # The pinned low-level initializer reports the actual provider failure directly.
            session = native.InferenceSession(opts, str(path), True, False)
            session.initialize_session(["CUDAExecutionProvider"], [{}], set())
            name, out = session.inputs_meta[0].name, session.outputs_meta[0].name
            record["registered_providers"] = session.get_providers()
            actual = []
            for i in range(0, len(inputs), batch):
                tensor = bench.np.concatenate(inputs[i:i + batch], axis=0)
                value, = session.run([out], {name: tensor}, None)
                actual.extend(value[j:j + 1] for j in range(batch))
                if i == 0:
                    profile = Path(session.end_profiling())
                    events = json.loads(profile.read_text())
                    providers = sorted({item["args"]["provider"] for item in events
                                        if item.get("cat") == "Node" and "provider" in item.get("args", {})})
                    record.update(profile_sha256=bench._sha256_file(profile), executed_node_providers=providers)
                    if providers != ["CUDAExecutionProvider"]:
                        raise RuntimeError(f"Strict CUDA node assignment not established: {providers}")
            record.update(bench._compare_outputs(expected, actual))
            record["status"] = "PASS" if record["parity_pass_fp32"] else "FAIL"
        except Exception as exc:
            record.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
        result["parity"][f"batch_{batch}"] = record
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    return int(any(row["status"] != "PASS" for row in result["parity"].values()))


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))

