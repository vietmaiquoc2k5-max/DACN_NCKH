"""Explicit CPU runtime for the checkpoint export verified in staging."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import torch
from ultralytics.data.augment import LetterBox
from ultralytics.engine.results import Results
from ultralytics.utils.nms import non_max_suppression
from ultralytics.utils.ops import scale_boxes

VERIFIED_EXPORT_SHA256 = "4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18"
VERIFIED_EXPORT_SIZE = 12_157_476
INPUT_SIZE = 416


class OnnxCpuModel:
    """Use the verified FireWatch export with an explicit CPU provider."""

    names = {0: "smoke", 1: "fire"}

    def __init__(
        self,
        path: str,
        *,
        intra_op_num_threads: Optional[int] = None,
        inter_op_num_threads: int = 1,
    ) -> None:
        with Path(path).open("rb") as stream:
            model_bytes = stream.read(VERIFIED_EXPORT_SIZE + 1)
        if len(model_bytes) != VERIFIED_EXPORT_SIZE or hashlib.sha256(model_bytes).hexdigest() != VERIFIED_EXPORT_SHA256:
            raise ValueError("ONNX checkpoint does not match the verified FireWatch export SHA-256")

        try:
            import onnxruntime
        except ImportError as exc:
            raise RuntimeError("ONNX CPU requires the optional onnxruntime dependency") from exc

        cpu_total = max(1, int(os.cpu_count() or 4))
        default_intra = min(8, max(2, cpu_total))
        resolved_intra = default_intra if intra_op_num_threads is None else max(1, min(cpu_total, int(intra_op_num_threads)))
        resolved_inter = max(1, min(4, int(inter_op_num_threads)))

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = resolved_intra
        options.inter_op_num_threads = resolved_inter
        self.intra_op_num_threads = resolved_intra
        self.inter_op_num_threads = resolved_inter
        self._session = onnxruntime.InferenceSession(
            model_bytes,
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self._session.disable_fallback()
        if self._session.get_providers() != ["CPUExecutionProvider"]:
            raise RuntimeError("ONNX Runtime CPUExecutionProvider is unavailable")

        model_input, = self._session.get_inputs()
        model_output, = self._session.get_outputs()
        if model_input.name != "images" or model_input.shape != [1, 3, INPUT_SIZE, INPUT_SIZE]:
            raise ValueError("ONNX input does not match the verified FireWatch export")
        if model_output.name != "predictions" or model_output.shape != [1, 6, 3549]:
            raise ValueError("ONNX output does not match the verified FireWatch export")
        self._letterbox = LetterBox(new_shape=(INPUT_SIZE, INPUT_SIZE), auto=False)

    def predict(
        self,
        frame: np.ndarray,
        *,
        conf: float,
        imgsz: int,
        device: str,
        iou: Optional[float] = None,
        max_det: int = 25,
        verbose: bool = False,
    ) -> list[Results]:
        """Preprocess, infer and decode a frame at the verified input size."""
        if device != "cpu" or imgsz != INPUT_SIZE:
            raise ValueError("The FireWatch ONNX export requires CPU and imgsz=416")
        image = self._letterbox(image=frame)
        tensor = cv2.dnn.blobFromImage(image, scalefactor=1.0 / 255.0, swapRB=True, crop=False)
        predictions = self._session.run(["predictions"], {"images": tensor})[0]
        iou_val = 0.7 if iou is None else max(0.0, min(1.0, float(iou)))
        boxes = non_max_suppression(
            torch.from_numpy(predictions),
            conf_thres=conf,
            iou_thres=iou_val,
            nc=2,
            max_det=max_det,
        )[0]
        if len(boxes):
            boxes[:, :4] = scale_boxes((INPUT_SIZE, INPUT_SIZE), boxes[:, :4], frame.shape[:2])
        return [Results(orig_img=frame, path="", names=self.names, boxes=boxes)]
