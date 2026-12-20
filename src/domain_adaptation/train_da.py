"""Huấn luyện Thích nghi miền (Domain Adaptation) cho YOLOv8 (MT4).

Đề tài NCKH: Phát hiện & cảnh báo cháy từ camera giám sát.
Mục tiêu MT4:
- Thực hiện 3 chiến lược Domain Adaptation từ trọng số ban đầu `best.pt`:
  1. Chiến lược 1 (Toàn bộ / Full): Fine-tune toàn bộ trọng số mạng trên tập `vn_dataset`.
  2. Chiến lược 2 (Đóng băng backbone / Freeze): Đóng băng 10 layer backbone (freeze=10),
     chỉ fine-tune neck và head trên tập `vn_dataset`.
  3. Chiến lược 3 (Đóng băng + Replay 20% / Freeze + Replay): Đóng băng 10 layer backbone (freeze=10),
     huấn luyện trên tập dữ liệu kết hợp `vn_replay_20.yaml`.

Ràng buộc nghiên cứu:
- Kích thước ảnh chuẩn hóa: imgsz = 640.
- Cố định Random Seed để đảm bảo tính tái lập (reproducibility).
- Augmentation vừa phải (hsv, scale, translate, fliplr, mosaic).
- Tuyệt đối không cài đặt kiến trúc Hope/CMS (chỉ dùng lý thuyết trong báo cáo).
"""
import os
import sys
import json
import time
import shutil
import argparse
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional

# Tối ưu matplotlib trên Windows
os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import yaml
import torch
from ultralytics import YOLO
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from src.training_guard import require_training_permit

# Định nghĩa 3 chiến lược theo đề cương
STRATEGIES_CONFIG = {
    "full": {
        "name": "Strategy 1: Full Fine-tuning",
        "desc": "Fine-tune toàn bộ trọng số mạng trên dữ liệu camera Việt Nam",
        "data_yaml": "data_vn.yaml",
        "freeze": None,
        "output_model": "da_full.pt"
    },
    "freeze": {
        "name": "Strategy 2: Freeze Backbone",
        "desc": "Đóng băng động toàn bộ backbone theo kiến trúc mô hình, chỉ fine-tune neck và head trên dữ liệu Việt Nam",
        "data_yaml": "data_vn.yaml",
        "freeze": "auto_backbone",
        "output_model": "da_freeze.pt"
    },
    "replay": {
        "name": "Strategy 3: Freeze Backbone + Replay 20% D-Fire",
        "desc": "Đóng băng động toàn bộ backbone + trộn 20% D-Fire chống quên thảm khốc (Catastrophic Forgetting)",
        "data_yaml": "vn_replay_20.yaml",
        "freeze": "auto_backbone",
        "output_model": "da_replay.pt"
    }
}


def resolve_backbone_freeze_count(model: Any, freeze_spec: Optional[Any]) -> Optional[int]:
    """Xác định động số module backbone cần đóng băng từ kiến trúc model thực tế.

    - YOLOv8n/s: 10 modules (model.0 .. model.9)
    - YOLO11n/s: 11 modules (model.0 .. model.10, bao gồm khối C2PSA)
    - RT-DETR-L: 10 modules (HGNetv2 backbone)
    Không hardcode chung freeze=10 cho mọi kiến trúc.
    """
    if freeze_spec is None:
        return None
    if isinstance(freeze_spec, int):
        if freeze_spec < 0:
            raise ValueError(f"freeze_count phải >= 0, nhận được: {freeze_spec}")
        return freeze_spec if freeze_spec > 0 else None
    if isinstance(freeze_spec, str) and freeze_spec.lower() in {"auto_backbone", "backbone"}:
        yaml_cfg = getattr(model, "yaml", None)
        if not isinstance(yaml_cfg, dict):
            inner = getattr(model, "model", None)
            yaml_cfg = getattr(inner, "yaml", None) if inner is not None else None
        if not isinstance(yaml_cfg, dict) or not yaml_cfg.get("backbone"):
            raise ValueError(
                "Không thể xác định số module backbone từ model.yaml['backbone']; "
                "từ chối fallback cứng freeze=10."
            )
        backbone_count = len(yaml_cfg["backbone"])
        if backbone_count <= 0:
            raise ValueError(f"model.yaml['backbone'] rỗng: {backbone_count}")
        return int(backbone_count)
    raise ValueError(f"Giá trị freeze_spec không hợp lệ: {freeze_spec!r}")


def apply_backbone_freeze(model: Any, freeze_spec: Optional[Any]) -> Dict[str, Any]:
    """Áp dụng đóng băng requires_grad=False thực tế cho backbone và giữ neck/head trainable."""
    inner = getattr(model, "model", model)
    freeze_count = resolve_backbone_freeze_count(model, freeze_spec)
    freeze_prefixes = tuple(f"model.{x}." for x in range(freeze_count or 0))

    frozen_params = 0
    trainable_params = 0
    total_params = 0
    for name, param in inner.named_parameters():
        numel = param.numel()
        total_params += numel
        if freeze_prefixes and name.startswith(freeze_prefixes):
            param.requires_grad = False
            frozen_params += numel
        else:
            param.requires_grad = True
            trainable_params += numel

    # Đóng băng thống kê BatchNorm trong backbone để tránh trôi running_mean/running_var
    if freeze_prefixes:
        for mod_name, module in inner.named_modules():
            if any(f"{mod_name}.".startswith(pfx) for pfx in freeze_prefixes):
                if isinstance(module, torch.nn.modules.batchnorm._BatchNorm):
                    module.eval()

    return {
        "freeze_count": int(freeze_count or 0),
        "frozen_param_count": frozen_params,
        "trainable_param_count": trainable_params,
        "total_param_count": total_params,
        "frozen_ratio": frozen_params / total_params if total_params > 0 else 0.0,
    }


def build_trainable_optimizer(model: Any, lr: float = 1e-3) -> torch.optim.Optimizer:
    """Khởi tạo optimizer chỉ chứa các tham số requires_grad=True (loại trừ hoàn toàn backbone đóng băng)."""
    inner = getattr(model, "model", model)
    trainable = [p for p in inner.parameters() if p.requires_grad]
    if not trainable:
        raise ValueError("Không có tham số trainable nào sau khi áp dụng freeze mask")
    return torch.optim.SGD(trainable, lr=lr)


def register_trainer_freeze_callbacks(
    model: Any,
    resolved_freeze: Optional[int],
) -> Dict[str, Any]:
    """Gắn callbacks vào Ultralytics trainer để bảo chứng đóng băng thực tế trong vòng lặp huấn luyện.

    Khắc phục điểm mù của Ultralytics BaseTrainer.build_optimizer() vốn đưa cả tham số
    requires_grad=False vào optimizer.param_groups, đồng thời giữ toàn bộ module chuẩn hóa
    (BatchNorm/Norm) trong backbone ở chế độ .eval() ngay cả sau khi trainer gọi model.train().
    """
    from ultralytics.utils.torch_utils import unwrap_model
    from src.domain_adaptation.contracts import (
        freeze_backbone_statistics,
        restrict_optimizer,
        state_digest,
    )

    audit: Dict[str, Any] = {
        "resolved_freeze": resolved_freeze,
        "callbacks_triggered": [],
        "optimizer_restricted": False,
        "optimizer_frozen_leak_count": None,
        "backbone_digest_before": None,
        "backbone_digest_after": None,
        "backbone_invariant": None,
        "neck_head_digest_before": None,
        "neck_head_digest_after": None,
        "neck_head_updated": None,
        "backbone_norm_all_eval": None,
    }
    if resolved_freeze is None or int(resolved_freeze) <= 0:
        return audit

    prefixes = tuple(f"model.{i}." for i in range(int(resolved_freeze)))

    def _neck_head_digest(raw_model: torch.nn.Module) -> str:
        import hashlib as _hl

        h = _hl.sha256()
        for name, param in sorted(raw_model.named_parameters()):
            if not name.startswith(prefixes) and ".dfl." not in name:
                arr = param.detach().cpu().contiguous()
                h.update(name.encode("utf-8"))
                h.update(arr.reshape(-1).view(torch.uint8).numpy().tobytes())
        return h.hexdigest()

    def _enforce_bn_eval_and_verify(raw_model: torch.nn.Module) -> bool:
        freeze_backbone_statistics(raw_model, prefixes)
        all_eval = True
        for name, mod in raw_model.named_modules():
            if any(name == pfx.rstrip(".") or name.startswith(pfx) for pfx in prefixes):
                if mod.training:
                    all_eval = False
        return all_eval

    def _on_train_start(trainer: Any) -> None:
        raw_model = unwrap_model(trainer.model)
        # 1) Khóa chặt requires_grad: backbone + .dfl -> False, neck/head -> True
        for name, param in raw_model.named_parameters():
            should_freeze = name.startswith(prefixes) or (".dfl." in name)
            param.requires_grad_(not should_freeze)
            if should_freeze:
                param.grad = None

        # 2) Loại bỏ 100% tham số đóng băng khỏi trainer.optimizer.param_groups & state
        if getattr(trainer, "optimizer", None) is not None:
            restrict_optimizer(trainer.optimizer, raw_model)
            frozen_ids = {id(p) for p in raw_model.parameters() if not p.requires_grad}
            leaked = sum(
                1
                for grp in trainer.optimizer.param_groups
                for p in grp["params"]
                if id(p) in frozen_ids
            )
            audit["optimizer_restricted"] = True
            audit["optimizer_frozen_leak_count"] = leaked
            if leaked != 0:
                raise RuntimeError(f"Optimizer still contains {leaked} frozen parameters")

        # 3) Đóng băng BatchNorm / running buffers trong backbone & chụp SHA-256 trước step
        audit["backbone_norm_all_eval"] = _enforce_bn_eval_and_verify(raw_model)
        audit["backbone_digest_before"] = state_digest(raw_model, prefixes)
        audit["neck_head_digest_before"] = _neck_head_digest(raw_model)
        # Đồng bộ EMA nếu đã khởi tạo
        if getattr(trainer, "ema", None) is not None and getattr(trainer.ema, "ema", None) is not None:
            freeze_backbone_statistics(unwrap_model(trainer.ema.ema), prefixes)
        audit["callbacks_triggered"].append("on_train_start")

    def _on_epoch_or_batch_start(trainer: Any) -> None:
        raw_model = unwrap_model(trainer.model)
        ok_eval = _enforce_bn_eval_and_verify(raw_model)
        audit["backbone_norm_all_eval"] = bool(audit["backbone_norm_all_eval"] and ok_eval)

    def _on_train_end(trainer: Any) -> None:
        raw_model = unwrap_model(trainer.model)
        ok_eval = _enforce_bn_eval_and_verify(raw_model)
        audit["backbone_norm_all_eval"] = bool(audit["backbone_norm_all_eval"] and ok_eval)
        after_bb = state_digest(raw_model, prefixes)
        after_nh = _neck_head_digest(raw_model)
        audit["backbone_digest_after"] = after_bb
        audit["neck_head_digest_after"] = after_nh
        audit["backbone_invariant"] = (after_bb == audit["backbone_digest_before"])
        audit["neck_head_updated"] = (after_nh != audit["neck_head_digest_before"])
        audit["callbacks_triggered"].append("on_train_end")
        if not audit["backbone_invariant"]:
            raise RuntimeError(
                "FROZEN_BACKBONE_MUTATION_DETECTED: backbone weights or BatchNorm buffers drifted!"
            )

    model.add_callback("on_train_start", _on_train_start)
    model.add_callback("on_train_epoch_start", _on_epoch_or_batch_start)
    model.add_callback("on_train_batch_start", _on_epoch_or_batch_start)
    model.add_callback("on_train_end", _on_train_end)
    return audit


def verify_freeze_layers(model: Any, freeze_count: Optional[Any]) -> Dict[str, Any]:
    """Kiểm tra và báo cáo trạng thái đóng băng layer của mô hình."""
    inner = getattr(model, "model", model)
    resolved_count = resolve_backbone_freeze_count(model, freeze_count)
    total_params = sum(p.numel() for p in inner.parameters())
    if resolved_count is None or resolved_count <= 0:
        return {
            "freeze_count": 0,
            "frozen_param_count": 0,
            "trainable_param_count": total_params,
            "total_param_count": total_params,
            "frozen_ratio": 0.0
        }

    # Ultralytics freeze=N đóng băng model.0 đến model.(N-1)
    frozen_params = 0
    trainable_params = 0

    freeze_prefixes = tuple(f"model.{x}." for x in range(resolved_count))
    for name, param in inner.named_parameters():
        if name.startswith(freeze_prefixes):
            frozen_params += param.numel()
        else:
            trainable_params += param.numel()

    return {
        "freeze_count": resolved_count,
        "frozen_param_count": frozen_params,
        "trainable_param_count": trainable_params,
        "total_param_count": total_params,
        "frozen_ratio": frozen_params / total_params if total_params > 0 else 0.0
    }


def train_single_strategy(
    strategy_key: str,
    base_weights: Path,
    output_dir: Path,
    epochs: int = 30,
    batch_size: int = 8,
    imgsz: int = 640,
    seed: int = 42,
    device: str = "auto",
    dry_run: bool = False
) -> Dict[str, Any]:
    """Huấn luyện một chiến lược Domain Adaptation cụ thể."""
    if strategy_key not in STRATEGIES_CONFIG:
        raise ValueError(f"Chiến lược không hợp lệ: {strategy_key}. Chọn một trong: {list(STRATEGIES_CONFIG.keys())}")

    cfg = STRATEGIES_CONFIG[strategy_key]
    data_yaml_path = PROJECT_ROOT / cfg["data_yaml"]
    if not dry_run:
        require_training_permit("legacy_domain_adaptation", output_dir / f"da_{strategy_key}_seed{seed}",
                                {"dataset_config": data_yaml_path, "checkpoint": base_weights},
                                {"strategy": strategy_key, "epochs": epochs, "batch": batch_size,
                                 "imgsz": imgsz, "seed": seed, "device": device},
                                require_replay=strategy_key == "replay")
    if not data_yaml_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file cấu hình dữ liệu: {data_yaml_path}")

    # Tự động chọn device
    if device == "auto":
        resolved_device = "cuda:0" if torch.cuda.is_available() else "cpu"
    else:
        resolved_device = device

    print("\n" + "=" * 70)
    print(f"🔥 CHIẾN LƯỢC: {cfg['name']}")
    print(f"   Mô tả: {cfg['desc']}")
    print(f"   Dữ liệu: {cfg['data_yaml']}")
    print(f"   Freeze backbone: {cfg['freeze']} layers")
    print(f"   Trọng số gốc: {base_weights}")
    print(f"   Epochs: {epochs} | Batch: {batch_size} | Imgsz: {imgsz} | Seed: {seed}")
    print(f"   Thiết bị: {resolved_device}")
    print("=" * 70)

    # Nạp mô hình gốc và xác định động số module backbone cần đóng băng
    model = YOLO(str(base_weights))
    resolved_freeze = resolve_backbone_freeze_count(model, cfg["freeze"])

    # Kiểm tra phân bố layer đóng băng
    freeze_info = apply_backbone_freeze(model, resolved_freeze)
    print(f"📊 Thông số Freeze Backbone (resolved_freeze={resolved_freeze}):")
    print(f"   • Tổng số tham số: {freeze_info['total_param_count']:,}")
    print(f"   • Tham số đóng băng: {freeze_info['frozen_param_count']:,} ({freeze_info.get('frozen_ratio', 0.0)*100:.1f}%)")
    print(f"   • Tham số huấn luyện: {freeze_info['trainable_param_count']:,}")

    run_name = f"da_{strategy_key}_seed{seed}"
    run_save_dir = output_dir / run_name

    if dry_run:
        print("💡 [DRY-RUN]: Kiểm tra cấu hình và mô hình hoàn tất thành công. Không thực thi epochs.")
        mock_output = output_dir / cfg["output_model"]
        return {
            "strategy": strategy_key,
            "status": "dry_run_success",
            "freeze_info": freeze_info,
            "data_yaml": str(data_yaml_path),
            "epochs": epochs,
            "seed": seed,
            "target_model_name": cfg["output_model"]
        }

    # Bắt đầu huấn luyện thực tế
    t0 = time.time()
    train_args = {
        "data": str(data_yaml_path),
        "epochs": epochs,
        "imgsz": imgsz,
        "batch": batch_size,
        "seed": seed,
        "device": resolved_device,
        "workers": 0 if sys.platform == "win32" else 2,
        "project": str(output_dir),
        "name": run_name,
        "exist_ok": True,
        "save": True,
        "save_period": 10,
        "plots": True,
        "amp": True if "cuda" in resolved_device else False,
        # Siêu tham số Augmentation chuẩn hóa vừa phải cho fine-tuning
        "hsv_h": 0.015,
        "hsv_s": 0.5,
        "hsv_v": 0.3,
        "degrees": 10.0,
        "translate": 0.1,
        "scale": 0.3,
        "fliplr": 0.5,
        "mosaic": 0.5,
    }

    if resolved_freeze is not None:
        train_args["freeze"] = resolved_freeze
    trainer_freeze_audit = register_trainer_freeze_callbacks(model, resolved_freeze)

    results = model.train(**train_args)
    elapsed_minutes = (time.time() - t0) / 60.0

    # Xác định file best weight sau khi train
    trained_best_pt = run_save_dir / "weights" / "best.pt"
    final_output_pt = output_dir / cfg["output_model"]

    if trained_best_pt.exists():
        # Sao chép và lưu riêng thành tên file chuẩn (da_full.pt, da_freeze.pt, da_replay.pt)
        shutil.copy2(trained_best_pt, final_output_pt)
        print(f"🎯 Đã lưu trọng số tối ưu chiến lược: {final_output_pt.resolve()}")

    res_summary = {
        "strategy": strategy_key,
        "status": "success",
        "training_time_min": elapsed_minutes,
        "epochs_completed": epochs,
        "seed": seed,
        "trained_best_pt": str(trained_best_pt) if trained_best_pt.exists() else None,
        "final_output_pt": str(final_output_pt) if final_output_pt.exists() else None,
        "freeze_info": freeze_info,
        "trainer_freeze_audit": trainer_freeze_audit,
        "results_dict": getattr(results, "results_dict", {})
    }
    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return res_summary


def run_domain_adaptation_pipeline(
    strategies: List[str],
    base_weights: Path = PROJECT_ROOT / "best.pt",
    output_dir: Path = PROJECT_ROOT / "runs" / "domain_adaptation",
    epochs: int = 30,
    batch_size: int = 8,
    imgsz: int = 640,
    seed: int = 42,
    device: str = "auto",
    dry_run: bool = False
) -> Dict[str, Any]:
    """Thực thi pipeline huấn luyện các chiến lược Thích nghi miền."""
    if not dry_run and (len(strategies) != 1 or output_dir.exists()):
        raise PermissionError("Training requires one permitted strategy and a new output directory")
    if not dry_run:
        require_training_permit("legacy_domain_adaptation", output_dir / f"da_{strategies[0]}_seed{seed}",
                                {"dataset_config": PROJECT_ROOT / STRATEGIES_CONFIG[strategies[0]]["data_yaml"],
                                 "checkpoint": base_weights},
                                {"strategy": strategies[0], "epochs": epochs, "batch": batch_size,
                                 "imgsz": imgsz, "seed": seed, "device": device},
                                require_replay=strategies[0] == "replay")
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "training_summary.json"

    print("=" * 70)
    print("🚀 BẮT ĐẦU PIPELINE HUẤN LUYỆN THÍCH NGHI MIỀN (TUẦN 5 - MT4)")
    print(f"  • Các chiến lược thực thi: {strategies}")
    print(f"  • Trọng số gốc: {base_weights}")
    print(f"  • Thư mục lưu kết quả: {output_dir}")
    print(f"  • Epochs: {epochs} | Batch: {batch_size} | Seed: {seed}")
    print(f"  • Chế độ Dry-Run: {dry_run}")
    print("=" * 70)

    pipeline_results = {}
    for strat in strategies:
        res = train_single_strategy(
            strategy_key=strat,
            base_weights=base_weights,
            output_dir=output_dir,
            epochs=epochs,
            batch_size=batch_size,
            imgsz=imgsz,
            seed=seed,
            device=device,
            dry_run=dry_run
        )
        pipeline_results[strat] = res

    # Ghi nhận summary
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(pipeline_results, f, indent=2, ensure_ascii=False)
    print(f"\n📑 Đã lưu tổng kết pipeline huấn luyện: {summary_path.resolve()}")

    return pipeline_results


def main():
    parser = argparse.ArgumentParser(description="Huấn luyện Thích nghi miền (MT4 Domain Adaptation)")
    parser.add_argument(
        "--strategy",
        type=str,
        default="all",
        choices=["all", "full", "freeze", "replay"],
        help="Chiến lược cần huấn luyện (full, freeze, replay, hoặc all)"
    )
    parser.add_argument("--weights", type=str, default="best.pt", help="Đường dẫn file trọng số ban đầu")
    parser.add_argument("--output-dir", type=str, default="runs/domain_adaptation", help="Thư mục lưu mô hình đầu ra")
    parser.add_argument("--epochs", type=int, default=30, help="Số epochs huấn luyện (mặc định 30)")
    parser.add_argument("--batch", type=int, default=8, help="Batch size (mặc định 8)")
    parser.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh đầu vào (mặc định 640)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed cố định (mặc định 42)")
    parser.add_argument("--device", type=str, default="auto", help="Thiết bị tính toán: auto, cuda:0, cpu")
    parser.add_argument("--dry-run", action="store_true", help="Chạy kiểm tra cấu hình không tốn chi phí huấn luyện")

    args = parser.parse_args()

    base_weights = Path(args.weights)
    if not base_weights.is_absolute():
        base_weights = PROJECT_ROOT / base_weights

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    if args.strategy == "all":
        strategies = ["full", "freeze", "replay"]
    else:
        strategies = [args.strategy]

    run_domain_adaptation_pipeline(
        strategies=strategies,
        base_weights=base_weights,
        output_dir=output_dir,
        epochs=args.epochs,
        batch_size=args.batch,
        imgsz=args.imgsz,
        seed=args.seed,
        device=args.device,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()

