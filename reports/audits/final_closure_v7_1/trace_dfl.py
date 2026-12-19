"""Trace raw box height to distribution focal loss logits at the disputed anchor."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
import onnxruntime as ort
import torch

from check_parity import HERE, YOLO, _letterbox, sha, paths


def probe(raw: np.ndarray, logits: np.ndarray, reference: np.ndarray) -> dict:
    """Compute height from top and bottom expectations at stride 16 in FP64."""
    anchor = 7998
    pair = logits[0, :, anchor].reshape(4, 16)[[1, 3]].astype("float64")
    p = np.exp(pair - pair.max(axis=1, keepdims=True))
    bins = p / p.sum(axis=1, keepdims=True) @ np.arange(16)
    height = float(raw[0, 3, anchor])
    return dict(top_bottom_logits=pair.tolist(), expected_bins=bins.tolist(), height_px=height,
                reconstructed_height_px=16 * float(bins.sum()),
                residual_px=height-16 * float(bins.sum()),
                archived_output_delta=float(np.max(np.abs(reference - raw))))


@torch.inference_mode()
def main(root: Path, folder: Path) -> None:
    """Check two frozen inputs, using the untouched graph with its auxiliary outputs."""
    meta = json.loads((HERE / "PARITY.json").read_bytes())
    clip = paths(root)[1]
    model = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    graph = folder / "m0.onnx"
    if (sha(clip), sha(model), sha(graph)) != (meta["clips"][clip.name], meta["checkpoint"],
                                             meta["onnx_sha256"]):
        raise RuntimeError("Input drift")
    torch.set_num_threads(3)
    net = YOLO(str(model)).model.float().cpu().eval()
    samples = {}
    cap = cv2.VideoCapture(str(clip))
    try:
        for i in (19, 20):
            cap.set(cv2.CAP_PROP_POS_FRAMES, meta["indices"][i])
            ok, img = cap.read()
            if not ok:
                raise ValueError("decode")
            samples[i] = _letterbox(img)
    finally:
        cap.release()
    report = {}
    for lane in ("pytorch", "cuda_1_EXHAUSTIVE", "cuda_0_EXHAUSTIVE", "cuda_0_DEFAULT"):
        baseline = np.load(folder / f"{lane}.npy", mmap_mode="r")
        if lane != "pytorch":
            _, tf32, algo = lane.split("_")
            options = ort.SessionOptions()
            options.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
            session = ort.InferenceSession(str(graph), sess_options=options, providers=[
                ("CUDAExecutionProvider", {"use_tf32": tf32, "cudnn_conv_algo_search": algo})])
            session.disable_fallback()
            if "CUDAExecutionProvider" not in session.get_providers():
                raise RuntimeError("provider mismatch")
        report[lane] = {}
        for index, image in samples.items():
            if lane == "pytorch":
                raw, outputs = net(torch.from_numpy(image))
                raw, logits = raw.numpy(), outputs["boxes"].numpy()
            else:
                raw, logits = session.run(["output0", "onnx::Reshape_733"], {"images": image})
            report[lane][index] = probe(raw, logits, baseline[index])
    with (folder / "DFL.json").open("x", encoding="utf8") as handle:
        json.dump(report, handle, indent=2)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
