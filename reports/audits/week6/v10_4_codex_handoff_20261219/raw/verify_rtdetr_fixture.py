"""Retry one RT-DETR trainer case in an isolated Windows CPU process."""

import json
import sys
import tempfile
from pathlib import Path

import cv2
import torch

from verify_trainer_fixture import make_dataset, run_case


def main(strategy: str, output: Path) -> None:
    if strategy not in {"freeze", "replay"}:
        raise ValueError(f"Unsupported strategy: {strategy}")
    torch.set_num_threads(2)
    torch.backends.mkldnn.enabled = False
    cv2.setNumThreads(1)
    with tempfile.TemporaryDirectory(prefix="fw-v104-rtdetr-") as scratch:
        root = Path(scratch)
        audit = run_case(make_dataset(root), root, "rtdetr-l", strategy)
        receipt = {
            "architecture": "rtdetr-l",
            "strategy": strategy,
            "status": "PASS",
            "scope": "SYNTHETIC_CPU_FIXTURE",
            "mkldnn_enabled": False,
            "audit": audit,
        }
        output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
