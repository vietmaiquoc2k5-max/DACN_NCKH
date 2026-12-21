"""Portable Windows training launcher. No camera, server or notification imports."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

from src.training_guard import require_training_permit, split_fingerprint, sha256

ROOT = Path(__file__).resolve().parent


def authorize(out, inputs, params, fingerprint, resume):
    permit = ROOT / "run-permit.json"
    scope = dict(schema="firewatch-training-permit-v1", operation="dfire_portable",
                 output=str(out), input_sha256={k: sha256(p) for k, p in inputs.items()},
                 parameters=params, resume=resume, dataset_fingerprint=fingerprint,
                 expires_utc=(datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat())
    permit.write_text(json.dumps(scope, indent=2), encoding="utf-8")
    digest = sha256(permit)
    print(permit.read_text(encoding="utf-8"))
    print("SHA256:", digest)
    if input("Kiem tra cau hinh tren. Go TRAIN de xac nhan: ").strip() != "TRAIN":
        raise SystemExit("Da huy.")
    os.environ["FIREWATCH_TRAINING_PERMIT"] = str(permit)
    os.environ["FIREWATCH_TRAINING_PERMIT_SHA256"] = digest
    require_training_permit("dfire_portable", out, inputs, params, resume=resume,
                            dataset_fingerprint=fingerprint)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "train", "resume"])
    args = parser.parse_args()
    os.chdir(ROOT)
    import torch
    import yaml
    from ultralytics import YOLO
    from ultralytics.utils.downloads import attempt_download_asset

    if not torch.cuda.is_available():
        raise SystemExit("Khong nhan GPU CUDA. Kiem tra nvidia-smi va driver NVIDIA.")
    print(torch.cuda.get_device_name(0), torch.ones(1, device="cuda").item())
    print("Kiem tra anh va nhan D-Fire ...")
    data = ROOT / "dataset"
    fingerprint = split_fingerprint(data)
    if fingerprint != (ROOT / "dataset.sha256").read_text().strip():
        raise SystemExit("Du lieu khong khop. Hay giai nen lai goi goc.")
    config = ROOT / "dfire.yaml"
    config.write_text(yaml.safe_dump(dict(path=data.as_posix(), train="train/images",
                                          val="val/images", names={0: "smoke", 1: "fire"})), encoding="utf-8")
    state = ROOT / "latest.json"
    resume = args.mode == "resume"
    if resume:
        if not state.exists():
            raise SystemExit("Chua co lan train nao.")
        params = json.loads(state.read_text())
        out = ROOT / "runs" / params["name"]
        if out.resolve().parent != ROOT / "runs":
            raise SystemExit("Thu muc khong hop le.")
        initial = out / "weights" / "last.pt"
    else:
        initial = Path(attempt_download_asset("yolo11s.pt")).resolve()
        batch = 8
        if args.mode == "train":
            batch = int(input("Batch 8 hoac 4 neu thieu VRAM [8]: ").strip() or 8)
            if batch not in (4, 8):
                raise SystemExit("Batch chi nhan 4 hoac 8.")
        params = dict(epochs=100, imgsz=640, batch=batch, device=0, workers=2, amp=True,
                      patience=30, project=str(ROOT / "runs"), name=datetime.now().strftime("dfire_%Y%m%d_%H%M%S"))
        out = ROOT / "runs" / params["name"]
    if not initial.is_file():
        raise SystemExit(f"Khong tim thay {initial}. Kiem tra ket noi mang hoac checkpoint.")
    if args.mode == "check":
        YOLO(str(initial))
        print("GPU, D-Fire va YOLO11s OK.")
        return
    authorize(out, {"dataset_config": config, "initial": initial}, params, fingerprint, resume)
    model = YOLO(str(initial))
    if resume:
        if params["project"] != str(ROOT / "runs") or Path(model.ckpt["train_args"]["save_dir"]).resolve() != out:
            raise SystemExit("Hay tiep tuc tai dung thu muc ban dau.")
        model.train(resume=True, device=0)
    else:
        state.write_text(json.dumps(params))
        model.train(data=str(config), **params)
    print("Ket qua:", out / "weights" / "best.pt")


if __name__ == "__main__":
    main()
