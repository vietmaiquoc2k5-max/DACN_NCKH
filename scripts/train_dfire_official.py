"""Hardened launcher for official D-Fire 6-run baseline training matrix.

By default, runs in ``--dry-run`` mode and NEVER invokes ``model.train()``,
``yolo train``, ``.backward()``, or ``optimizer.step()``.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.dfire_training_readiness import (
    atomic_write_json,
    collect_environment_readiness,
    compute_file_sha256,
    estimate_matrix_resources,
    verify_dfire_dataset_integrity,
    verify_execution_guard,
    verify_parent_checkpoint,
    verify_splits_and_leakage,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
LOGGER = logging.getLogger("train_dfire_official")


def _build_matrix_plan(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Build deterministic 6-run matrix plan (2 models x 3 seeds)."""
    hp = config["training_hyperparameters"]
    plan: list[dict[str, Any]] = []
    for model_key, model_spec in config["models"].items():
        for seed in hp["seeds"]:
            plan.append(
                {
                    "run_name": f"dfire_{model_key}_seed{seed}_ep{hp['epochs']}",
                    "model_key": model_key,
                    "architecture": model_spec["architecture"],
                    "parent_path": model_spec["parent_path"],
                    "seed": int(seed),
                    "epochs": int(hp["epochs"]),
                    "batch": int(hp["batch"]),
                    "imgsz": int(hp["imgsz"]),
                    "optimizer": hp["optimizer"],
                    "amp": bool(hp["amp"]),
                    "device": hp["device"],
                    "resume": bool(hp["resume"]),
                    "save_period": int(hp["save_period"]),
                }
            )
    return plan


def run_preflight(config_path: Path, verify_decode: bool = True) -> dict[str, Any]:
    """Execute full fail-closed preflight across dataset, splits, parents, and env."""
    config_sha = compute_file_sha256(config_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    manifest_path = (PROJECT_ROOT / config["manifest_path"]).resolve()
    dataset_root = Path(config["dataset_root"])
    reserved_test_dir = Path(config["reserved_test_dir"])
    artifacts_root = Path(config["artifacts_root"])

    dataset_res = verify_dfire_dataset_integrity(
        manifest_path=manifest_path,
        dataset_root=dataset_root,
        splits=("train", "val"),
        verify_image_decode=verify_decode,
    )
    # Strip per-image hash dict from receipt to keep JSON compact
    dataset_summary = {k: v for k, v in dataset_res.items() if k != "physical_image_hashes"}

    split_res = verify_splits_and_leakage(
        manifest_path=manifest_path,
        dataset_root=dataset_root,
        reserved_test_dir=reserved_test_dir,
        expected_reserved_test_count=int(config.get("expected_reserved_test_count", 4306)),
    )

    parent_results: dict[str, Any] = {}
    for model_key, model_spec in config["models"].items():
        parent_results[model_key] = verify_parent_checkpoint(
            model_key=model_key,
            checkpoint_path=Path(model_spec["parent_path"]),
        )

    hp = config["training_hyperparameters"]
    resources = estimate_matrix_resources(
        epochs=int(hp["epochs"]),
        models=list(config["models"].keys()),
        seeds=list(hp["seeds"]),
        save_period=int(hp["save_period"]),
        artifacts_root=artifacts_root,
    )

    env_res = collect_environment_readiness(
        requirements_training_path=PROJECT_ROOT / "requirements-training.txt"
    )

    parents_ok = all(
        res.get("status") == "VERIFIED_OFFICIAL_PARENT"
        for res in parent_results.values()
    )
    preflight_passed = (
        dataset_summary["status"] == "PASS"
        and split_res["status"] == "PASS"
        and parents_ok
        and resources["disk_sufficient"]
    )

    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "config_path": str(config_path),
        "config_sha256": config_sha,
        "preflight_passed": preflight_passed,
        "dataset_integrity": dataset_summary,
        "split_and_leakage": split_res,
        "parent_checkpoints": parent_results,
        "resource_estimate": resources,
        "environment_readiness": env_res,
        "planned_matrix": _build_matrix_plan(config),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for hardened D-Fire training readiness launcher."""
    parser = argparse.ArgumentParser(
        description="FireWatch D-Fire Official Training Readiness & Guarded Launcher"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "configs" / "training" / "dfire_baseline.yaml",
        help="Path to locked training YAML config.",
    )
    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Run fail-closed preflight and exit without scheduling training.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run preflight and print the 6-run matrix without executing training.",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Request training execution (blocked unless valid approval JSON is provided).",
    )
    parser.add_argument(
        "--approval",
        type=Path,
        default=None,
        help="Path to signed JSON approval file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write JSON readiness receipt atomically.",
    )
    parser.add_argument(
        "--skip-image-decode",
        action="store_true",
        help="Skip cv2.imread decode check (hash checks still run).",
    )
    args = parser.parse_args(argv)

    if not args.preflight_only and not args.execute:
        args.dry_run = True

    preflight_report = run_preflight(
        args.config.resolve(), verify_decode=not args.skip_image_decode
    )
    guard = verify_execution_guard(
        execute=args.execute,
        approval_path=args.approval,
        preflight_passed=preflight_report["preflight_passed"],
        expected_config_sha256=preflight_report["config_sha256"],
    )
    preflight_report["execution_guard"] = guard
    preflight_report["training_executed"] = False

    if args.output is not None:
        atomic_write_json(args.output.resolve(), preflight_report)
        LOGGER.info("Wrote readiness receipt to %s", args.output)

    LOGGER.info(
        "Preflight=%s | GuardMode=%s | Reason=%s | Runs=%d",
        preflight_report["preflight_passed"],
        guard["mode"],
        guard.get("reason", "OK"),
        len(preflight_report["planned_matrix"]),
    )

    if args.execute and not guard["authorized"]:
        LOGGER.error("Execution blocked fail-closed: %s", guard["reason"])
        return 2
    if args.execute and guard["authorized"]:
        LOGGER.error(
            "Execution guard passed, but training invocation is disabled in V1.0 hardening."
        )
        return 3
    if not preflight_report["preflight_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

