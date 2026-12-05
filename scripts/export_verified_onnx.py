"""Verify or reproducibly export the FireWatch 416x416 ONNX CPU artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.onnx_cpu_model import (  # noqa: E402
    INPUT_SIZE,
    VERIFIED_EXPORT_SHA256,
    VERIFIED_EXPORT_SIZE,
    OnnxCpuModel,
)

VERIFIED_BEST_PT_SHA256 = "b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f"


def sha256_file(path: Path) -> tuple[int, str]:
    """Return byte size and SHA-256 hex digest for a file."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def verify_onnx(onnx_path: Path) -> dict[str, object]:
    """Verify ONNX byte size, SHA-256, and CPUExecutionProvider runtime contract."""
    size, sha256 = sha256_file(onnx_path)
    model = OnnxCpuModel(str(onnx_path))
    return {
        "mode": "verify-only",
        "onnx_path": str(onnx_path),
        "bytes": size,
        "sha256": sha256,
        "matches_verified_sha256": sha256 == VERIFIED_EXPORT_SHA256 and size == VERIFIED_EXPORT_SIZE,
        "providers": model._session.get_providers(),
        "names": model.names,
    }


def export_onnx(weights_path: Path, output_path: Path) -> dict[str, object]:
    """Export best.pt to 416x416 ONNX (opset 17, dynamo=False) and check SHA-256."""
    import torch
    from ultralytics import YOLO

    pt_size, pt_sha256 = sha256_file(weights_path)
    if pt_sha256 != VERIFIED_BEST_PT_SHA256:
        raise ValueError(f"weights SHA-256 mismatch: {pt_sha256} != {VERIFIED_BEST_PT_SHA256}")

    yolo = YOLO(str(weights_path))
    pt_model = yolo.model.float().cpu().eval()
    dummy = torch.zeros((1, 3, INPUT_SIZE, INPUT_SIZE), dtype=torch.float32)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        pt_model,
        dummy,
        str(output_path),
        opset_version=17,
        dynamo=False,
        input_names=["images"],
        output_names=["predictions"],
    )

    out_size, out_sha256 = sha256_file(output_path)
    return {
        "mode": "export",
        "weights_path": str(weights_path),
        "weights_bytes": pt_size,
        "weights_sha256": pt_sha256,
        "output_path": str(output_path),
        "output_bytes": out_size,
        "output_sha256": out_sha256,
        "expected_sha256": VERIFIED_EXPORT_SHA256,
        "byte_identical_to_verified": (
            out_sha256 == VERIFIED_EXPORT_SHA256 and out_size == VERIFIED_EXPORT_SIZE
        ),
    }


def main() -> int:
    """CLI entry point for verifying or exporting firewatch-best-416.onnx."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", type=Path, help="Verify an existing ONNX file")
    parser.add_argument("--export", action="store_true", help="Export ONNX from best.pt")
    parser.add_argument("--weights", type=Path, default=PROJECT_ROOT / "best.pt")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "firewatch-best-416.onnx",
    )
    args = parser.parse_args()

    if args.verify_only:
        result = verify_onnx(args.verify_only)
    elif args.export:
        result = export_onnx(args.weights, args.output)
    else:
        parser.error("Specify --verify-only <path> or --export")
        return 2

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

