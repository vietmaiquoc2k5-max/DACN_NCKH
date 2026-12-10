# FireWatch Week 6 — Source file discovery audit

**Overall PARTIAL. Scientific Gate BLOCKED. Phase 3 ineligible.**

The fetched Week 6 branch and workspace both started at `dba26bed73d5a4cd9a1b26149631cb4d420c75f2`. This report is the aggregate record for inventory run `file_discovery_20261210_125951`. The historical review package was read as Git blobs at `469992308dae646d37ae2036fb9741ec5338d02e`. Its source commit is recorded per file in the local SHA ledger. [Pinned historical review package](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/469992308dae646d37ae2036fb9741ec5338d02e/runs/week6_human_review_audit_20261206_ebf22804).

## Coverage

| Scope | Located and checked | Review or acceptance |
| --- | --- | --- |
| M0 catalog | 60/60 candidate records, 17/17 distinct source videos with matching SHA, 60/60 matching evidence frames | 0/60 human verified. 14 frame/PTS holds. |
| Positive Gate | 5/5 events reference 4 distinct files. 5/5 SHA matches and 2/5 original time windows inside their verified streams. | 0/5 agreed. 5 independent reviews outstanding. |
| Negative Gate | 13/13 files present, 13/13 SHA matches and 1/13 strict EOF verified. | 0/13 human verified and 0/18,000 seconds admissible. |
| MT2 | 5 matching checkpoints across YOLOv8n and YOLO11n. | 10 planned detector runs and the B2 checkpoint absent from the checked locations. |

## Catalog

All 60 original candidate IDs join to catalog and mapping rows. The current source video and evidence frame hashes agree with the archived claims. The V6 replay agrees with the current catalog for 60/60 rows. The archive run receipt binds the candidate output to the M0 checkpoint. Every reviewer and adjudicator status comes from the existing records.

Fourteen candidates remain on frame/PTS hold. The local inventory lists the affected IDs. V6 found nearby packet timestamps, and the exact archived crop-to-presentation-frame mapping still requires qualified review. The historical reviewer worksheets and adjudication master are present in Git on the pinned main snapshot. Local V6 blank packets were located and checked independently.

## Positive event timing

The offsets below come from the first-annotator fields of the archived GT lines. Video duration comes from a checksum-bound decoded PTS receipt and is corroborated by a current stream metadata probe.

| Event | Archived offset (s) | Decoded video duration (s) | Difference (s) |
| --- | ---: | ---: | ---: |
| `VAL_POS_07_FIRE` | 80.28 | 73.88 | 6.400 |
| `VAL_POS_08_FIRE` | 25.80 | 10.7061 | 15.094 |
| `VAL_POS_08_SMOKE` | 25.80 | 10.7061 | 15.094 |

The 6 same-name alternate files found in the workspace all match their corresponding worksheet source SHA. They supply the same bytes and duration. Each affected event needs the original annotation timebase or approved source mapping. Two events have time windows inside the currently bound source. All five still await a second review.

## Negative decode and exposure

| Current strict result | Files |
| --- | ---: |
| DECODE_ERROR | 1 |
| NORMAL_EOF | 1 |
| UNKNOWN_EOF | 11 |

The audit classified current results using the existing FFmpeg/FFprobe/OpenCV auditor on the physical files. A clean FFmpeg exit can coexist with `UNKNOWN_EOF` when the decoded frame count or presentation timeline fails reconciliation. The historical EOF label for `VN_NEG_48` is `TRUNCATED_STREAM`, its current strict result is `DECODE_ERROR`, and it remains excluded.

The strict EOF files contribute 35.10 seconds of technically reviewable coverage before human and protocol checks. The Gate validator exited 0 and reported `BLOCKED` with 0/18,000 admissible seconds and `phase_3_eligible=false`.

## MT2 and approval checklist

| Architecture | Local seeds | Missing documented runs |
| --- | --- | --- |
| YOLOv8n | 42, 123, 456 | Training commit and approved split lineage |
| YOLO11n | 123, 456 | Seed 42, training commit and approved split lineage |
| YOLOv8s, YOLO11s, RT-DETR-L | — | Seeds 42, 123 and 456 for each architecture |
| B1 color + motion | Historical static color receipt | Approved matched-coverage color and motion evaluation |
| B2 MobileNetV3-Small | Historical classification report | Approved weights, config and matched evaluation receipt |

The local D-Fire scan enumerated 17,221 train, 4,700 validation and 2,153 test files. It rehashed the equal-size candidates and confirmed 2,547 distinct exact SHA overlaps between train and validation. The observed exact test overlap was zero. Scene-level overlap and the original split-to-training-run bindings still require approval.

1. Bind the original release, label version and split manifests to SHA-256 and document how duplicate sources and related scenes are assigned.
2. Approve each architecture, seed, checkpoint SHA, configuration, training source commit and training log.
3. Freeze the evaluation tool commit, metric definitions, device, split and reporting scope. B2 uses frame classification metrics.
4. Obtain protocol approval for the evaluation and record the resulting artifact digests.

## Local evidence and reproduction

The other seven requested files are alongside this report in the workspace. They include per-record paths and review-related data and are retained locally. The filename-based search included the repository, dataset, run, artifact and checkpoint locations. Historical machine paths were evaluated as recorded aliases. The local ledger distinguishes working file bytes, expected hashes, normalized Git blob hashes and missing locations.

Raw commands, per-file decoder records, output and exits are under `%TEMP%/firewatch-week6-discovery-20261210_125951`. Run the following from the repository root with the local Python 3.10 environment and matching input artifacts.

```powershell
git fetch origin fix/week6-eof-auditor-closure-20261208
python -B <scratch>/probe_negative.py <scratch>
python -B <v5-scratch>/dfire_exact_overlap.py
python -B -m scripts.validate_week6_gate --output-dir <scratch>/current-gate
python -B <scratch>/build_inventory.py <scratch>
python -B <scratch>/validate_inventory.py <scratch>
```

Use a fresh report directory and scratch path for a repeat. The executed ledger records command output, exit status and SHA-256. Dataset, split, annotation and reviewer fields were verified against their source records.
