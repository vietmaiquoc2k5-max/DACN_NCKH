# Week 6 controlled closure execution

Run `week6_controlled_closure_20261214_8b78f1d2` started on `week6/technical-closure-20261208` at `1a870485d7684b3f739aad3ba1d15c40340f9624`. The working tree was clean at intake and the GitHub branch matched. This report records aggregate results. Raw review records, previews, source paths from runtime logs, and the image-level ledger were retained locally under the ignored run directory.

**Scientific Gate remains `BLOCKED`; `phase_3_eligible=false`.** The latest scientific receipt is Recovery V1. It records 0/5 positive events agreed, 0/13 negative videos verified, and 0/18,000 seconds of eligible exposure. FAR remains undefined. Neither draft read-back nor full decode changes eligibility. [Gate receipt](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

| Area | Evidence from this run | Remaining blocker |
| --- | --- | --- |
| Positive GT | Read-only read-back found POS_07 r3, POS_08 r3, POS_17 r4 and POS_18 r7. Each remains a Draft with an empty event list. Created preview frames adjacent to historical boundaries for five events. | Source mapping, event confirmation, independent review and signatures. Preview frames do not establish event boundaries. |
| Negative GT and decode | All 13 negative video IDs had Draft records in the local snapshot. The database hash stayed stable and SQLite reported zero changes. Across 21 positive/negative media inputs, all source hashes matched; 20 reached `NORMAL_EOF`. Strict FFmpeg stopped at 2,533 decoded frames on `VN_NEG_48` with exit `3199971767`. | Disposition for `VN_NEG_48`, source authority, signed intervals and paired baseline/temporal coverage. |
| Phase 3 authorization | The runner now blocks execution for untrusted Gate receipts before reading their declared artifact paths or creating output. | An approved trust root and authenticated, fresh permit bound to the actual run inputs. This change enforces the lock while that verifier is pending. |
| MT2 | Hashed 17,221 Train and 4,700 Val D-Fire images. The ledger has 2,547 overlapping SHA-256 groups and 5,094 paths. All five existing YOLO checkpoint hashes match their receipt. | Split disposition, loader-at-training lineage, B2 weights and incomplete detector/seed coverage. |
| MT4 | Local receipts and checkpoint hashes agreed for the three seed-42 pilots, each with 30 epochs and common M0, dataset and config digests. Replay reports 585 VN and 147 D-Fire presentations per epoch (20.08%). | Per-image replay lineage, seeds 123/456 and independent Test. Replay pilot remains below the target with VN +1.58 pp and D-Fire −3.05 pp. |
| MT5 | Existing staging, loopback and file-replay receipts were reviewed. | Physical four-camera throughput, soak and timed photo delivery. |

## Targeted verification

Windows project virtual environment, Python `3.10.11`, pytest `9.2.0`. The command ran on the modified working tree before this commit. Result `22 passed in 4.25s`, exit `0`. SHA-256 of the local pytest log is `c12f9c9bc2d764a2cca2e8f16594802b1938bf63d41e92d1335f191fa4339f18`. The local run manifest SHA-256 is `cb79046ca731b047481e06e36f414e9e3ed60dd4bdf42c7e50aef029b68c267b`.

```powershell
& '.\.venv\Scripts\python.exe' -B -m pytest --noconftest -p no:cacheprovider -q --tb=long tests/test_week6_ablation_execution_guard.py tests/test_week6_gate_fail_closed.py
```

To reproduce local evidence collection from the repository root, prepare a fresh parent directory under `runs` and run `scripts/week6/collect_local_closure_evidence.py` separately with `--section drafts`, `--section dfire`, and `--section cohort`. Pass a separate output directory that does not yet exist for each invocation. The Draft section requires an authorized, inactive SQLite snapshot. Keep the outputs local.
