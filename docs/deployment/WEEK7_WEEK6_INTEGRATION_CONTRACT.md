# FireWatch Week 7 ↔ Week 6 integration contract

**Protocol:** `firewatch.week6.model-package/v1`  
**Package schema:** [week6-model-package.schema.json](../../configs/contracts/week6-model-package.schema.json)<br>
**Opt-in runtime profile:** [week7_baseline_provisional.json](../../configs/runtime/week7_baseline_provisional.json)<br>
**Runtime profile schema:** [runtime-config.schema.json](../../configs/runtime/runtime-config.schema.json)

## Activation boundary

The repository's Week 6 protocol still marks its Operating Point `PROVISIONAL`
and `UNLOCKED`; it also says 24 of 35 Ground Truth events are awaiting second
review. The available evidence registry records `phase_3_eligible: false`.
This contract does not open that gate or permit Phase 3/Ablation execution.

The application currently defaults to the tracked root `best.pt` (SHA-256
`b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`). The
Week 6 protocol baseline is a different tracked checkpoint at
`runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (SHA-256
`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`). The
profile in `configs/runtime/` binds the latter checkpoint to the provisional
Week 6 values. It is prepared but **not active**; setting
`FIREWATCH_RUNTIME_CONFIG` is an explicit model/configuration switch.

## Required package contents

Every candidate package must record:

- A versioned protocol ID and candidate ID.
- Checkpoint path, SHA-256, architecture, and exact `0=SMOKE`, `1=FIRE` class
  mapping.
- Every backend export's path and SHA-256, runtime/backend name, input layout,
  shape, data type, color order, preprocessing, NMS implementation and IoU,
  and output schema.
- An Operating Point version and values, kept `PROVISIONAL` until the existing
  scientific process authorizes a change.
- The dataset manifest SHA-256 and split scope `train_val_only`.
- The evaluation report SHA-256, evaluation scope, and honest state
  (`NOT_RUN`, `BLOCKED`, or `PROVISIONAL`).
- Compatibility findings for class mapping, input shape, preprocessing, NMS,
  and output schema. `NOT_VERIFIED` is valid evidence of an uncompleted check;
  it does not permit activation.

File hashes must be recomputed from the files in the package. A path alone,
filename alone, or model metadata alone does not establish identity. Do not
rewrite dataset manifests, Ground Truth, splits, or historical evaluation
artifacts to make a candidate pass.

## Runtime contract

The opt-in runtime profile is validated before manager workers start. It checks
the checkpoint exists at the configured path and matches its SHA-256; a missing
or mismatched checkpoint fails closed without searching for a substitute. It
also validates architecture metadata, class mapping, backend, device, image
size, confidence/NMS values, K/N, feature threshold, cooldown, event gap, and
the `PROVISIONAL` status.

The implemented inference backend is `ultralytics_pt`. An explicit `cpu` or
`cuda:N` device is honored; an unavailable CUDA request raises an error. `auto`
uses the existing automatic device choice. Other backends are rejected instead
of silently falling back. The app's detector output remains a list of
`DetectionBox` values with `cls_id`, normalized `label`, `confidence`, pixel
`xyxy`, normalized `norm_xywh`, and `track_id`. Incoming OpenCV frames are BGR
HWC `uint8`; the Ultralytics predictor owns its RGB conversion, resize/letterbox,
normalization, and NMS. The provisional baseline uses image size 640, confidence
0.35, and NMS IoU 0.70, matching the Week 6 protocol's baseline inference
settings.

The `event_gap_sec` value is retained in the runtime profile and exposed with
the Operating Point metadata for evaluation handoff. It does not currently merge
or suppress live SQLite event rows; live event grouping behavior remains
unchanged pending an authorized evaluation and acceptance decision.

The detector verifies the configured checkpoint hash and class mapping before
activation. A failed live model switch keeps the last known-good detector active
and returns the rejected candidate's error. This is an operational rollback,
not an approval to change a scientific Operating Point.

## Explicit activation and rollback

1. Review the candidate manifest and ensure its hashes and all compatibility
   findings are backed by real artifacts. Do not activate while any required
   finding is `INCOMPATIBLE` or `NOT_VERIFIED`.
2. Keep a private copy of the current `.env` and runtime profile. Do not put
   credentials in the profile, report, or logs.
3. Only after the existing reviewers and Gate authorize the candidate, set
   `FIREWATCH_RUNTIME_CONFIG` to its profile and restart FireWatch. Refreshing a
   browser tab does not load a new profile.
4. If startup validation or the post-activation smoke check fails, unset
   `FIREWATCH_RUNTIME_CONFIG`, restore the prior `FIREWATCH_MODEL_PATH` value,
   and restart. The previous default model and settings are not overwritten by
   the opt-in profile.

Validation command for the prepared profile (hash/config check only; no model
inference or scientific evaluation):

```powershell
\.venv-week7-shared\Scripts\python.exe -c "from src.runtime_config import RuntimeInferenceConfig; c=RuntimeInferenceConfig.from_file('configs/runtime/week7_baseline_provisional.json'); print(c.checkpoint_sha256, c.operating_point_status, c.backend)"
```

