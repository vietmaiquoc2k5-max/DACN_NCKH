"""Confirm the live CUDA predictor dtype independently from the wrapper model."""
from pathlib import Path
import sys
import json

import cv2
from check_parity import HERE, paths

sys.path.insert(0, str(Path.cwd()))
from src.detector import SharedFireSmokeDetector, _fp16_options


def inspect(root: Path) -> dict:
    """Capture a live pre-forward dtype from the actual prediction backend."""
    rec = json.loads((HERE / "PARITY.json").read_bytes())
    model = root / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    detector = SharedFireSmokeDetector(model_path=str(model.resolve()), device="cuda:0",
                                      imgsz=640, expected_sha256=rec["checkpoint"])
    cap = cv2.VideoCapture(str(paths(root)[1]))
    try:
        ok, img = cap.read()
        if not ok:
            raise RuntimeError("read error")
        detector.submit_frame_result(img, cam_id="dtype", frame_id=1)
        pred = detector.model.predictor
        backend = pred.model
        event = dict(options=_fp16_options(), wrapper_dtype=str(next(detector.model.model.parameters()).dtype),
                     predictor_fp16=backend.fp16, predictor_quantize=pred.args.quantize)
        def before(module, inputs):
            event.update(actual_input_dtype=str(inputs[0].dtype), device=str(inputs[0].device))
        hook = backend.register_forward_pre_hook(before)
        try:
            res = detector.submit_frame_result(img, cam_id="dtype", frame_id=2)
            event["status"] = res.status.value
        finally:
            hook.remove()
        return event
    finally:
        cap.release()
        detector.close()


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]))))
