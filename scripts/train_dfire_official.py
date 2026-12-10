"""Hardened launcher for official D-Fire 6-run baseline training matrix (V1.2).

By default, runs in ``--dry-run`` mode and NEVER invokes ``model.train()``,
``yolo train``, ``.backward()``, or ``optimizer.step()``.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import subprocess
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
    compute_effective_config_sha256,
    compute_file_sha256,
    estimate_matrix_resources,
    validate_training_config,
    verify_dfire_dataset_integrity,
    verify_execution_guard,
    verify_parent_checkpoint,
    verify_pre_execution_drift,
    verify_splits_and_leakage,
    verify_ultralytics_args_compatibility,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
LOGGER = logging.getLogger("train_dfire_official")

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z0-9_]+):-([^}]+)\}")


def _expand_env_default(value: str) -> str:
    """Expand ``${VAR:-default}`` patterns using os.environ."""
    return _ENV_PATTERN.sub(lambda m: os.environ.get(m.group(1), m.group(2)), value)


def _get_git_provenance(repo_root: Path = PROJECT_ROOT) -> dict[str, Any]:
    """Collect current source SHA and working-tree status."""
    head_proc = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    status_proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "source_sha": head_proc.stdout.strip() if head_proc.returncode == 0 else None,
        "working_tree_clean": status_proc.returncode == 0 and not status_proc.stdout.strip(),
    }


def _build_matrix_plan(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Build deterministic 6-run matrix plan (2 models x 3 seeds)."""
    hp = config["training_hyperparameters"]
    plan: list[dict[str, Any]] = []
    for model_key, model_spec in config["models"].items():
        parent_path = _expand_env_default(str(model_spec["parent_path"]))
        for seed in hp["seeds"]:
            plan.append(
                {
                    "run_name": f"dfire_{model_key}_seed{seed}_ep{hp['epochs']}",
                    "model_key": model_key,
                    "architecture": model_spec["architecture"],
                    "parent_path": parent_path,
                    "seed": int(seed),
                    "epochs": int(hp.get("epochs", 50)),
                    "batch": int(hp.get("batch", 8)),
                    "imgsz": int(hp.get("imgsz", 640)),
                    "workers": int(hp.get("workers", 0)),
                    "optimizer": hp.get("optimizer", "SGD"),
                    "lr0": float(hp.get("lr0", 0.01)),
                    "lrf": float(hp.get("lrf", 0.01)),
                    "momentum": float(hp.get("momentum", 0.937)),
                    "weight_decay": float(hp.get("weight_decay", 0.0005)),
                    "warmup_epochs": int(hp.get("warmup_epochs", 3)),
                    "cos_lr": bool(hp.get("cos_lr", False)),
                    "amp": bool(hp.get("amp", True)),
                    "deterministic": bool(hp.get("deterministic", True)),
                    "device": hp.get("device", 0),
                    "resume": bool(hp.get("resume", False)),
                    "save_period": int(hp.get("save_period", 1)),
                    "exist_ok": bool(hp.get("exist_ok", False)),
                }
            )
    return plan


def run_preflight(
    config_path: Path,
    verify_decode: bool = True,
    screen_near_duplicates: bool = True,
    near_dup_queue_output: Path | None = None,
    inventory_output_path: Path | None = None,
) -> dict[str, Any]:
    """Execute full fail-closed preflight across config, dataset, test, splits, parents, and env."""
    config_sha = compute_file_sha256(config_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    effective_config_sha = compute_effective_config_sha256(config)
    git_prov = _get_git_provenance()

    manifest_path = (PROJECT_ROOT / config["manifest_path"]).resolve()
    reserved_test_manifest_path = (
        (PROJECT_ROOT / config["reserved_test_manifest_path"]).resolve()
        if config.get("reserved_test_manifest_path")
        else None
    )
    env_lock_path = (
        (PROJECT_ROOT / config["env_lock_path"]).resolve()
        if config.get("env_lock_path")
        else None
    )
    dataset_root = Path(_expand_env_default(str(config["dataset_root"])))
    reserved_test_dir = Path(_expand_env_default(str(config["reserved_test_dir"])))
    artifacts_root = Path(_expand_env_default(str(config["artifacts_root"])))

    config_val = validate_training_config(config, artifacts_root=artifacts_root)
    args_compat = verify_ultralytics_args_compatibility(config)

    dataset_res = verify_dfire_dataset_integrity(
        manifest_path=manifest_path,
        dataset_root=dataset_root,
        splits=("train", "val"),
        verify_image_decode=verify_decode,
        expected_manifest_sha256=config.get("expected_manifest_sha256"),
    )
    dataset_summary = {k: v for k, v in dataset_res.items() if k != "physical_image_hashes"}

    split_res = verify_splits_and_leakage(
        manifest_path=manifest_path,
        dataset_root=dataset_root,
        reserved_test_dir=reserved_test_dir,
        expected_reserved_test_count=int(config.get("expected_reserved_test_count", 4306)),
        reserved_test_manifest_path=reserved_test_manifest_path,
        expected_reserved_test_manifest_sha256=config.get("expected_reserved_test_manifest_sha256"),
        screen_near_duplicates=screen_near_duplicates,
        inventory_output_path=inventory_output_path,
    )
    if (
        near_dup_queue_output is not None
        and split_res.get("near_duplicate_screening", {}).get("pending_human_review_count", 0) > 0
    ):
        atomic_write_json(near_dup_queue_output, split_res["near_duplicate_screening"])

    parent_results: dict[str, Any] = {}
    for model_key, model_spec in config.get("models", {}).items():
        p_path = Path(_expand_env_default(str(model_spec["parent_path"])))
        parent_results[model_key] = verify_parent_checkpoint(
            model_key=model_key,
            checkpoint_path=p_path,
        )

    hp = config.get("training_hyperparameters", {})
    resources = estimate_matrix_resources(
        epochs=int(hp.get("epochs", 50)),
        models=list(config.get("models", {}).keys()),
        seeds=list(hp.get("seeds", [])),
        save_period=int(hp.get("save_period", 1)),
        artifacts_root=artifacts_root,
    )

    env_res = collect_environment_readiness(
        requirements_training_path=PROJECT_ROOT / "requirements-training.txt",
        env_lock_path=env_lock_path,
    )

    parents_ok = bool(parent_results) and all(
        res.get("status") == "VERIFIED_OFFICIAL_PARENT"
        for res in parent_results.values()
    )
    near_dup_ok = bool(split_res.get("near_duplicate_screening", {}).get("executed")) and (
        int(split_res.get("near_duplicate_screening", {}).get("pending_human_review_count", 0)) == 0
    )
    preflight_passed = (
        verify_decode
        and config_val["status"] == "PASS"
        and args_compat["status"] == "PASS"
        and dataset_summary["status"] == "PASS"
        and split_res["status"] == "PASS"
        and near_dup_ok
        and parents_ok
        and env_res["status"] == "PASS"
        and bool(env_res.get("cuda", {}).get("available"))
        and bool(resources.get("disk_sufficient"))
    )

    if dataset_summary["status"] != "PASS":
        readiness_status = "BLOCKED_DATASET_HASH_MISMATCH"
    elif not near_dup_ok:
        readiness_status = "BLOCKED_NEAR_DUPLICATE_REVIEW"
    elif preflight_passed:
        readiness_status = "READY_AWAITING_APPROVAL"
    else:
        readiness_status = "BLOCKED_PREFLIGHT"

    return {
        "schema_version": "1.2.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_provenance": git_prov,
        "config_path": str(config_path),
        "config_sha256": config_sha,
        "effective_config_sha256": effective_config_sha,
        "artifacts_root": str(artifacts_root).replace("\\", "/"),
        "official_preflight_mode": "OFFICIAL" if verify_decode else "DIAGNOSTIC_ONLY",
        "preflight_passed": preflight_passed,
        "training_readiness_status": readiness_status,
        "infrastructure_status": "INFRASTRUCTURE_READY",
        "trainer_execution_status": "TRAINER_EXECUTION_NOT_VERIFIED",
        "approval_status": "AWAITING_USER_APPROVAL",
        "config_validation": config_val,
        "ultralytics_args_compatibility": args_compat,
        "dataset_integrity": dataset_summary,
        "split_and_leakage": split_res,
        "parent_checkpoints": parent_results,
        "resource_estimate": resources,
        "environment_readiness": env_res,
        "planned_matrix": _build_matrix_plan(config),
    }


def build_arg_parser() -> argparse.ArgumentParser:
    """Build CLI parser with mutually exclusive execution modes."""
    parser = argparse.ArgumentParser(
        description="FireWatch D-Fire Official Training Readiness & Guarded Launcher"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "configs" / "training" / "dfire_baseline.yaml",
        help="Path to locked training YAML config.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--preflight-only",
        action="store_true",
        help="Run fail-closed preflight and exit without scheduling training.",
    )
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Run preflight and print the 6-run matrix without executing training (default).",
    )
    mode_group.add_argument(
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
        "--near-dup-output",
        type=Path,
        default=None,
        help="Optional path to save near-duplicate summary JSON.",
    )
    parser.add_argument(
        "--near-dup-inventory-csv",
        type=Path,
        default=Path(os.environ.get("FIREWATCH_ARTIFACTS_ROOT", r"D:\workspace\FIREWATCH_TRAINING_ARTIFACTS"))
        / "near_duplicate_inventory"
        / "dfire_near_duplicate_inventory.csv",
        help="Path outside source tree to write full near-duplicate candidate CSV.",
    )
    parser.add_argument(
        "--skip-image-decode",
        action="store_true",
        help="Diagnostic mode only: skip cv2.imread decode check (cannot pass official preflight).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for hardened D-Fire training readiness launcher."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if not args.preflight_only and not args.execute:
        args.dry_run = True

    preflight_report = run_preflight(
        args.config.resolve(),
        verify_decode=not args.skip_image_decode,
        near_dup_queue_output=args.near_dup_output,
        inventory_output_path=args.near_dup_inventory_csv,
    )
    cfg_raw = yaml.safe_load(args.config.resolve().read_text(encoding="utf-8"))
    manifest_p = (PROJECT_ROOT / cfg_raw["manifest_path"]).resolve()
    test_man_p = (
        (PROJECT_ROOT / cfg_raw["reserved_test_manifest_path"]).resolve()
        if cfg_raw.get("reserved_test_manifest_path")
        else None
    )
    env_lock_p = (
        (PROJECT_ROOT / cfg_raw["env_lock_path"]).resolve()
        if cfg_raw.get("env_lock_path")
        else None
    )
    parent_paths = {
        k: Path(_expand_env_default(str(v["parent_path"])))
        for k, v in cfg_raw.get("models", {}).items()
    }
    git_now = _get_git_provenance()
    drift_res = verify_pre_execution_drift(
        preflight_report=preflight_report,
        config_path=args.config.resolve(),
        manifest_path=manifest_p,
        reserved_test_manifest_path=test_man_p,
        env_lock_path=env_lock_p,
        parent_paths=parent_paths,
        current_source_sha=git_now.get("source_sha"),
        working_tree_clean=git_now.get("working_tree_clean"),
    )
    preflight_report["drift_guard"] = drift_res
    effective_preflight_ok = bool(preflight_report["preflight_passed"]) and not drift_res["drift_detected"]

    parent_shas = {
        k: v.get("sha256", "")
        for k, v in preflight_report.get("parent_checkpoints", {}).items()
    }
    guard = verify_execution_guard(
        execute=args.execute,
        approval_path=args.approval,
        preflight_passed=effective_preflight_ok,
        expected_config_sha256=preflight_report["config_sha256"],
        expected_effective_config_sha256=preflight_report["effective_config_sha256"],
        expected_manifest_sha256=preflight_report["dataset_integrity"].get("manifest_sha256"),
        expected_reserved_test_manifest_sha256=(
            preflight_report.get("split_and_leakage", {})
            .get("reserved_test_membership", {})
            .get("manifest_sha256")
        ),
        expected_parent_sha256=parent_shas,
        expected_source_sha=preflight_report.get("source_provenance", {}).get("source_sha"),
        expected_env_lock_sha256=preflight_report.get("environment_readiness", {}).get("env_lock_sha256"),
        expected_artifacts_root=preflight_report.get("artifacts_root"),
    )
    preflight_report["execution_guard"] = guard
    preflight_report["training_executed"] = False
    preflight_report["official_training_runs_started"] = 0

    if args.output is not None:
        atomic_write_json(args.output.resolve(), preflight_report)
        LOGGER.info("Wrote readiness receipt to %s", args.output)

    LOGGER.info(
        "Mode=%s | Preflight=%s | Readiness=%s | GuardMode=%s | Reason=%s | Runs=%d",
        preflight_report["official_preflight_mode"],
        preflight_report["preflight_passed"],
        preflight_report["training_readiness_status"],
        guard["mode"],
        guard.get("reason", "OK"),
        len(preflight_report["planned_matrix"]),
    )

    if args.execute and not guard["authorized"]:
        LOGGER.error("Execution blocked fail-closed: %s", guard["reason"])
        return 2
    if args.execute and guard["authorized"]:
        LOGGER.error(
            "Execution guard passed, but training invocation is disabled in V1.2 readiness."
        )
        return 3
    if not preflight_report["preflight_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
