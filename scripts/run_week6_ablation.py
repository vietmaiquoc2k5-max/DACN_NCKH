#!/usr/bin/env python3
"""Ablation Runner for Week 6: One-factor sensitivity sweep on Validation split only.
Enforces strict test split protection and blocks event optimization when GT is pending.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import math
import sys
import time
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')
LOG = logging.getLogger('week6_ablation')


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def check_split_protection(split: str) -> None:
    """Enforce strict isolation: Test split is forbidden for tuning or ablation."""
    if split.lower() == 'test':
        raise ValueError(
            'TEST_SPLIT_FORBIDDEN_FOR_TUNING: Week 6 ablation is strictly confined to '
            'the validation split. The test split is held-out and must never be used '
            'for parameter sweeps or model tuning.'
        )
    if split.lower() not in ('val', 'validation'):
        raise ValueError(f'INVALID_SPLIT: Expected "val", got "{split}"')


def require_phase3_authorization(gate_path: Path | None, approved: bool) -> None:
    """Reject Phase 3 execution until a trusted permit verifier is provisioned."""
    if not approved or gate_path is None:
        raise PermissionError("PHASE3_APPROVAL_REQUIRED: explicit approval and a gate receipt are required")
    try:
        receipt = json.loads(gate_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PermissionError("VALIDATION_GATE_INVALID_RECEIPT") from error
    if not isinstance(receipt, dict):
        raise PermissionError("VALIDATION_GATE_INVALID_RECEIPT")
    if receipt.get("validation_gate_status") != "PASSED" or receipt.get("phase_3_eligible") is not True:
        raise PermissionError("VALIDATION_GATE_BLOCKED: a passing gate receipt is required")

    # The legacy Gate format carries no authenticated permit. Receipt fields
    # cannot provision a trust root or authorize reads of its artifact paths.
    raise PermissionError("PHASE3_TRUSTED_PERMIT_REQUIRED: approved trust and run-input verification are not provisioned")


def authorize_scoped_ablation(operator_path: Path, run_files: dict[str, Path]) -> dict:
    """Verify live experiment inputs against operator configuration and signed evidence."""
    from src.trust_verifier import evaluate_scientific_gate_bundle

    operator_bytes = operator_path.read_bytes()
    operator = json.loads(operator_bytes.decode('utf-8-sig'))
    if not isinstance(operator, dict) or operator.get('schema') != 'firewatch-operator-scope-v1':
        raise PermissionError('INVALID_OPERATOR_SCOPE_CONFIGURATION')
    paths = {name: Path(value).resolve(strict=True) for name, value in operator['artifact_paths'].items()}
    for name, actual in run_files.items():
        if name not in paths or paths[name] != actual.resolve(strict=True):
            raise PermissionError(f'UNBOUND_ABLATION_INPUT: {name}')
    result = evaluate_scientific_gate_bundle(
        Path(operator['trust_root_path']), Path(operator['bundle_path']), production_mode=True,
        scope_path=Path(operator['scope_path']), scope_sha256=operator['scope_sha256'],
        trust_root_sha256=operator['trust_root_sha256'], artifact_paths=paths,
    )
    if result.get('phase_3_eligible') is not True or result.get('validation_gate_status') != 'PASSED':
        raise PermissionError(f"SCOPED_SCIENTIFIC_GATE_BLOCKED: {result.get('blockers', [])}")
    verify_validation_snapshot(run_files['validation_data_yaml'], paths['dataset_manifest'])
    return {**result, 'operator_configuration_sha256': hashlib.sha256(operator_bytes).hexdigest()}


def verify_validation_snapshot(data_yaml: Path, manifest: Path) -> None:
    """Check the exact file-backed Validation snapshot consumed by the image runner."""
    data = yaml.safe_load(data_yaml.read_text(encoding='utf-8'))
    root_field = data.get('path') if isinstance(data, dict) else None
    if (not isinstance(data, dict) or data.get('val') != 'images/val' or 'download' in data
            or (root_field is not None and (not isinstance(root_field, str) or not Path(root_field).is_absolute()))):
        raise PermissionError('UNSUPPORTED_VALIDATION_DATA_LAYOUT')
    root = Path(root_field).resolve(strict=True) if root_field else data_yaml.resolve().parent
    dirs = {kind: root / kind / 'val' for kind in ('images', 'labels')}
    if (not all(path.is_dir() and path.resolve() == path for path in dirs.values())
            or (root / 'labels' / 'val.cache').exists()):
        raise PermissionError('VALIDATION_SNAPSHOT_ALIAS_OR_UNVERIFIED_CACHE')
    expected = {kind: {} for kind in dirs}
    with manifest.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['original_split'] != 'val':
                continue
            image, label = Path(row['image']), Path(row['label'])
            if (image.parts != ('val', 'images', image.name) or label.parts != ('val', 'labels', label.name)
                    or image.stem != label.stem or label.suffix != '.txt'
                    or image.name in expected['images'] or label.name in expected['labels']):
                raise PermissionError('VALIDATION_MANIFEST_PATH_INVALID')
            expected['images'][image.name] = row['image_sha256']
            expected['labels'][label.name] = row['proposed_label_sha256']
    for kind, directory in dirs.items():
        if not expected[kind] or {p.name for p in directory.iterdir()} != set(expected[kind]):
            raise PermissionError('VALIDATION_SNAPSHOT_MEMBERSHIP_MISMATCH')
        for name, pin in expected[kind].items():
            path = directory / name
            if not path.is_file() or path.resolve() != path or sha256_file(path) != pin:
                raise PermissionError('VALIDATION_SNAPSHOT_BYTES_MISMATCH')


def check_validation_gt_status(gt_path: Path) -> dict[str, Any]:
    """Inspect Ground Truth verification status for validation positive videos."""
    if not gt_path.exists():
        return {'status': 'MISSING_GT_FILE', 'verified_count': 0, 'pending_count': 0,
                'is_blocked': True, 'reason': 'Ground Truth file is missing'}

    lines = [json.loads(l) for l in gt_path.read_text(encoding='utf-8').splitlines() if l.strip()]
    val_videos = {'POS_07', 'POS_08', 'POS_17', 'POS_18', 'VN_POS_07', 'VN_POS_08', 'VN_POS_17', 'VN_POS_18'}
    
    val_events = [e for e in lines if e.get('video_id') in val_videos]
    verified_val = [e for e in val_events if e.get('verification_status') == 'cross_verified']
    pending_val = [e for e in val_events if e.get('verification_status') == 'pending_verification']

    is_blocked = len(val_events) != 5 or len(verified_val) != 5
    return {
        'total_gt_events': len(lines),
        'val_events_count': len(val_events),
        'verified_val_events': len(verified_val),
        'pending_val_events': len(pending_val),
        'is_blocked': is_blocked,
        'reason': (
            'VALIDATION_EVENT_GROUND_TRUTH_PENDING_VERIFICATION: '
            f'{len(verified_val)}/5 validation positive events are cross-verified.'
        ) if is_blocked else 'VERIFIED'
    }


def run_ablation_sweep(
    plan_path: Path,
    protocol_path: Path,
    checkpoint_path: Path,
    data_yaml: Path,
    output_dir: Path,
    split: str = 'val',
    resume: bool = True,
    dry_run: bool = False,
    gate_result_path: Path | None = None,
    phase3_approved: bool = False,
    operator_scope_path: Path | None = None,
) -> dict[str, Any]:
    """Execute one-factor sensitivity ablation according to plan."""
    check_split_protection(split)
    if not dry_run and operator_scope_path is None:
        require_phase3_authorization(gate_result_path, phase3_approved)
    elif not dry_run and not phase3_approved:
        raise PermissionError('PHASE3_APPROVAL_REQUIRED')
    elif not dry_run and gate_result_path is not None:
        raise PermissionError('USE_OPERATOR_SCOPE_WITHOUT_STANDALONE_GATE_JSON')
    plan_bytes = plan_path.read_bytes()
    protocol_bytes = protocol_path.read_bytes()
    plan = json.loads(plan_bytes.decode('utf-8'))
    protocol = yaml.safe_load(protocol_bytes.decode('utf-8'))
    matrix = plan.get('ablation_one_factor_matrix', [])
    unsupported_axes = {item['axis'] for item in matrix} - {'imgsz', 'conf'}
    if unsupported_axes and not dry_run:
        raise ValueError(f'EVENT_ABLATION_RUNNER_REQUIRED: {sorted(unsupported_axes)}')
    
    # Verify checkpoint
    ckpt_sha = sha256_file(checkpoint_path)
    expected_sha = protocol['checkpoints']['winning_model']['sha256']
    if ckpt_sha != expected_sha:
        raise ValueError(f'CHECKPOINT_SHA_MISMATCH: {ckpt_sha} != {expected_sha}')

    gt_path = ROOT / protocol['manifests']['ground_truth_events']['path']
    authorization = None
    if not dry_run and operator_scope_path is not None:
        authorization = authorize_scoped_ablation(operator_scope_path, {
            'experiment_config': protocol_path, 'checkpoint:strategy_c': checkpoint_path,
            'ablation_plan': plan_path, 'validation_data_yaml': data_yaml, 'ground_truth_events': gt_path,
        })
        for name, data in (('ablation_plan', plan_bytes), ('experiment_config', protocol_bytes)):
            if hashlib.sha256(data).hexdigest() != authorization['artifact_sha256'].get(name):
                raise PermissionError(f'RUNTIME_CONFIGURATION_CHANGED: {name}')
    gt_check = check_validation_gt_status(gt_path)
    if not dry_run and gt_check['is_blocked']:
        raise PermissionError(gt_check['reason'])
    output_dir.mkdir(parents=True, exist_ok=True)

    results_csv = output_dir / 'ablation_results.csv'
    results_json = output_dir / 'ablation_results.json'
    inputs = {
        'protocol_sha256': sha256_file(protocol_path),
        'data_yaml': str(data_yaml.resolve()),
        'data_yaml_sha256': sha256_file(data_yaml) if data_yaml.is_file() else None,
        'ground_truth_sha256': sha256_file(gt_path) if gt_path.is_file() else None,
        'gate_receipt_sha256': sha256_file(gate_result_path) if not dry_run and gate_result_path else None,
    }
    if authorization is not None:
        inputs['scoped_authorization'] = authorization

    existing_runs = {}
    if results_json.exists() or results_csv.exists():
        if not resume or not results_json.exists():
            raise FileExistsError('Use a fresh output directory to preserve existing ablation results.')
        previous = json.loads(results_json.read_text(encoding='utf-8'))
        if (previous.get('dry_run') is not dry_run or previous.get('checkpoint_sha256') != ckpt_sha
                or previous.get('inputs') != inputs):
            raise ValueError('ABLATION_RESUME_MISMATCH: use a fresh output directory.')
        existing_runs = {
            (r['axis'], str(r['value']), r['config_hash']): r
            for r in previous['runs'] if r['status'] in {'DRY_RUN', 'MEASURED'}
        }

    executed_runs = []
    model = None
    if not dry_run:
        from ultralytics import YOLO

        model = YOLO(str(checkpoint_path))

    for item in matrix:
        axis = item['axis']
        val = item['value']
        run_key = f"{axis}_{val}"

        baseline_cfg = item.get('baseline', {'imgsz': 640, 'conf': 0.35, 'k': 3, 'n': 8})
        current_cfg = dict(baseline_cfg)
        if axis == 'k_n':
            current_cfg['k'] = val[0]
            current_cfg['n'] = val[1]
        else:
            current_cfg[axis] = val

        config_str = json.dumps(current_cfg, sort_keys=True)
        config_hash = hashlib.sha256(config_str.encode('utf-8')).hexdigest()[:16]
        previous_run = existing_runs.get((axis, str(val), config_hash))
        if previous_run is not None:
            executed_runs.append(previous_run)
            continue

        LOG.info('%s ablation run [%s]: axis=%s, value=%s, cfg=%s',
                 'Planning' if dry_run else 'Executing', run_key, axis, val, current_cfg)

        run_record: dict[str, Any] = {
            'run_id': f"ablation_{run_key}_{config_hash}",
            'axis': axis,
            'value': val,
            'config': current_cfg,
            'config_hash': config_hash,
            'model_sha256': ckpt_sha,
            'split': split,
            'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'event_level_status': 'BLOCKED' if gt_check['is_blocked'] else 'NOT_RUN',
            'event_level_block_reason': gt_check['reason'] if gt_check['is_blocked'] else None
        }

        if dry_run:
            run_record.update({
                'status': 'DRY_RUN',
                'map50': None,
                'map50_95': None,
                'smoke_map50': None,
                'fire_map50': None,
            })
        else:
            # Evaluate detector at specified imgsz and conf on validation set
            eval_imgsz = current_cfg['imgsz']
            eval_conf = current_cfg['conf'] if axis == 'conf' else 0.001
            try:
                metrics = model.val(
                    data=str(data_yaml),
                    split='val',
                    imgsz=eval_imgsz,
                    conf=eval_conf,
                    iou=protocol['inference_parameters']['iou_nms'],
                    device='cuda:0',
                    workers=0,
                    plots=False,
                    verbose=False
                )
                box = metrics.box
                ap_idx = list(box.ap_class_index)
                per_class = {}
                for pos, idx in enumerate(ap_idx):
                    c_name = {0: 'smoke', 1: 'fire'}.get(int(idx), str(idx))
                    per_class[c_name] = float(box.ap50[pos])

                run_record.update({
                    'status': 'MEASURED',
                    'map50': float(box.map50),
                    'map50_95': float(box.map),
                    'smoke_map50': per_class.get('smoke', None),
                    'fire_map50': per_class.get('fire', None),
                })
            except Exception as err:
                LOG.error('Evaluation failed for run %s: %s', run_key, err)
                run_record.update({
                    'status': 'ERROR',
                    'error': str(err)
                })

        executed_runs.append(run_record)

    summary = {
        'dry_run': dry_run,
        'plan_sha256': sha256_file(plan_path),
        'inputs': inputs,
        'protocol_version': protocol.get('protocol_version'),
        'checkpoint_path': str(checkpoint_path),
        'checkpoint_sha256': ckpt_sha,
        'validation_gt_status': gt_check,
        'operating_point_status': protocol.get('operating_point', {}).get('status', 'PROVISIONAL'),
        'total_planned_runs': len(matrix),
        'total_completed_runs': len(executed_runs),
        'runs': executed_runs
    }

    results_json.write_text(json.dumps(summary, indent=2), encoding='utf-8')

    # Write CSV
    if executed_runs:
        fieldnames = [
            'run_id', 'axis', 'value', 'map50', 'map50_95', 'smoke_map50', 'fire_map50',
            'status', 'event_level_status', 'config_hash', 'timestamp'
        ]
        with open(results_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            for r in executed_runs:
                writer.writerow(r)

    LOG.info('Ablation sweep completed: %d runs recorded to %s and %s', len(executed_runs), results_csv, results_json)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=ROOT / 'configs/research/week6_experiment_plan.json')
    parser.add_argument('--protocol', type=Path, default=ROOT / 'configs/experiments/week6_protocol.yaml')
    parser.add_argument(
        '--checkpoint',
        type=Path,
        default=ROOT / 'runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt'
    )
    parser.add_argument(
        '--data-yaml',
        type=Path,
        default=ROOT / 'runs/benchmarks/week5_domain_adaptation/gpu_training/run_replay_20_percent_seed42/vn.yaml'
    )
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'runs/benchmarks/week6_ablation')
    parser.add_argument('--split', type=str, default='val', help='Evaluation split (strictly val only)')
    parser.add_argument('--no-resume', action='store_true', help='Do not resume from existing results')
    parser.add_argument('--dry-run', action='store_true', help='Validate setup and generate plan without running inference')
    parser.add_argument('--gate-result', type=Path, help='Current Validation Gate receipt')
    parser.add_argument('--phase3-approved', action='store_true', help='Phase 3 has received explicit approval')
    parser.add_argument('--operator-scope', type=Path, help='Trusted local config with independent Gate pins and input paths')
    args = parser.parse_args()

    try:
        run_ablation_sweep(
            plan_path=args.plan,
            protocol_path=args.protocol,
            checkpoint_path=args.checkpoint,
            data_yaml=args.data_yaml,
            output_dir=args.output_dir,
            split=args.split,
            resume=not args.no_resume,
            dry_run=args.dry_run,
            gate_result_path=args.gate_result,
            phase3_approved=args.phase3_approved,
            operator_scope_path=args.operator_scope,
        )
        return 0
    except Exception as err:
        LOG.error('Ablation runner aborted: %s', err)
        return 1


if __name__ == '__main__':
    sys.exit(main())
