"""Repeat frozen V7.1 comparison with native fixed batch four and no CPU EP fallback."""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnx
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "final_closure_v7_1"))
import check_parity as prior


@torch.inference_mode()
def main(out: Path) -> None:
    """Require identical inputs and actual detections before comparing providers."""
    out.mkdir(exist_ok=False)
    meta = json.loads((prior.HERE / "PARITY.json").read_bytes())
    torch.set_num_threads(3)
    root = Path("../..")
    weights = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    if prior.sha(weights) != meta["checkpoint"]:
        raise ValueError("M0")
    frames = []
    for i, path in enumerate(prior.paths(root)):
        if prior.sha(path) != meta["clips"][path.name]:
            raise ValueError("Clip")
        cap = cv2.VideoCapture(str(path))
        try:
            for index in meta["indices"][12*i:12*i+12]:
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, index):
                    raise ValueError("Seek")
                ok, image = cap.read()
                if not ok:
                    raise ValueError("Decode")
                frames.append(prior._letterbox(image))
        finally:
            cap.release()
    digest = hashlib.sha256(np.concatenate(frames).tobytes()).hexdigest()
    if digest != meta["tensor_sha256"]:
        raise ValueError("Preprocessing")
    batches = [np.concatenate(frames[i:i+4]) for i in range(0, 48, 4)]
    yolo = prior.YOLO(str(weights))
    if [yolo.names[i].lower() for i in range(2)] != ["smoke", "fire"]:
        raise ValueError("Mapping")
    net = yolo.model.float().cpu().eval()
    ref = [net(torch.from_numpy(x))[0].numpy() for x in batches]
    graph = out / "m0-b4.onnx"
    torch.onnx.export(net, torch.zeros_like(torch.from_numpy(batches[0])), str(graph),
                      input_names=["images"], output_names=["output0"], opset_version=17,
                      do_constant_folding=True, dynamo=False)
    onnx.checker.check_model(str(graph))
    receipt = dict(tensor_sha256=digest, graph=prior.sha(graph), ort=prior.ort.__version__,
                   gpu=torch.cuda.get_device_name(), torch=torch.__version__, checkpoint=meta["checkpoint"], results={})

    def flatten(outputs: list) -> list:
        return [one for batch in outputs for one in np.split(batch, 4)]

    for flag, algo in [(1, "EXHAUSTIVE"), (0, "EXHAUSTIVE"), (0, "HEURISTIC"), (0, "DEFAULT")]:
        raw, info = prior.cuda_run(graph, batches, flag, out, algo)
        result = prior.compare(flatten(ref), flatten(raw))
        if not result["reference_detections"]:
            raise ValueError("Empty fixture")
        name = f"tf32_{flag}_{algo}"
        receipt["results"][name] = dict(**result, **info)
        print(name, result["fully_matched_frames"], result["matched_detections"],
              result["coord_max_abs_diff"], result["score_max_abs_diff"], result["parity_pass_fp32"])
    (out / "PARITY_B4.json").write_text(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
