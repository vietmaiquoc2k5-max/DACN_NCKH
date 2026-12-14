# Week 6 targeted regression evidence

Branch `week6/technical-closure-20261208`. The baseline before the fixes was `764d15f07d174922b69c0a11d029f5042c94b284`.

The six changed source and test files address stale Draft revisions in Ground Truth Studio, cause disagreements and invalid timestamps in the M0 Failure Catalog, and discovery of the canonical B2 checkpoint path.

## Commands and output

Codex ran these commands in `D:\DACN_NCKH` on 2026-12-14 with the project virtual environment, Python `3.10.11` and pytest `9.2.0`.

```powershell
& '.\.venv\Scripts\python.exe' -B -m pytest --noconftest -p no:cacheprovider -q --tb=long tests/test_gt_studio_ui.py tests/test_gt_studio_independent_rounds.py tests/test_gt_studio_annotations.py tests/test_gt_studio_integrity.py tests/test_gt_studio_independence.py tests/test_week6_mt2_checkpoint_discovery.py tests/test_week6_recovery_readiness.py tests/test_week6_failure_catalog_validator.py tests/test_week6_gate_fail_closed.py
& '.\.venv\Scripts\python.exe' -B -m pytest --noconftest -p no:cacheprovider -q --tb=long tests/test_week6_ablation_execution_guard.py -k 'approval_alone or passing_flags or cannot_be_reused or partially_reviewed'
```

```text
................................................................         [100%]
64 passed in 102.04s (0:01:42)
....                                                                     [100%]
4 passed, 3 deselected in 0.54s
```

Both commands exited `0`. The earlier PowerShell transcript supplied by the project owner reported `29 passed in 64.58s`, `35 passed in 5.93s`, and `4 passed, 3 deselected in 0.31s`, each with exit code `0`. That transcript did not record a source fingerprint. The two commands above were run on the working tree immediately before this evidence was recorded.

## Source fingerprints

The following values are Git blob IDs of the raw working-tree bytes from `git hash-object --no-filters`, so line-ending normalization can change the corresponding staged blob IDs.

| Path | Raw Git blob ID |
| --- | --- |
| `ground_truth_studio/app.py` | `d7e67b82f137883372efc590ce3dc5e92ba65c72` |
| `scripts/week6/eval_mt2_standardized.py` | `49936bd6129e3b71e63a6177505c1291c3e6e305` |
| `scripts/week6/validate_failure_catalog.py` | `b4e2f022f62b5ac25f2832f31ac917bfb6b578ab` |
| `tests/test_gt_studio_ui.py` | `0e09fc7ba3dceee5335bc7cea2bae113997859d4` |
| `tests/test_week6_failure_catalog_validator.py` | `500c1a31612a45313cab7501f4b2220223fc657f` |
| `tests/test_week6_mt2_checkpoint_discovery.py` | `4c88660cf42ff1f7287a30966268111f25dd3d66` |

The B2 checkpoint-discovery test is absent from the baseline commit. The baseline cannot reproduce the complete command set. The three deselected Phase 3 cases cover default runner refusal, rejection of event axes by the image runner, and dry-run resume behavior.

## Scientific Gate

Scientific Gate remains `BLOCKED` with `phase_3_eligible=false`. The Recovery V1 receipt records 0/5 positive events agreed, 0/13 negative videos verified, and 0/18,000 seconds of admissible negative exposure. The targeted tests use isolated fixtures and leave the scientific decision to the Gate protocol. [Recovery V1 Gate receipt](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)
