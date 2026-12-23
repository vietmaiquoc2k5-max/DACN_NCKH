# FireWatch Week 7 Completion Report — 2026-12-06

## Result

**PARTIAL — NOT ACCEPTED.** The repository changes and software checks below are
complete. Week 7 operational acceptance still needs authorized live camera
sources, configured Telegram delivery, a Docker/MediaMTX runtime, and real
hardware performance and stability evidence. No throughput, alert-delivery, or
soak result is inferred from unit tests or synthetic diagnostics.

## Repository and scientific state

- Branch: `main`; initial and final `HEAD`: `5b0034aea227a8832ee8b84840d3a8f70a3d34b0`.
- The working tree was clean at the start. Changes remain uncommitted; nothing
  was pushed or merged.
- Week 6 Operating Point remains `PROVISIONAL` and `UNLOCKED`; 24 of 35 Ground
  Truth events are still pending second review. The evidence registry still has
  `phase_3_eligible: false`.
- No Ground Truth, split, dataset manifest, checkpoint, or historical scientific
  evaluation artifact was changed. The tracked default `best.pt` remains the
  active default. Its SHA-256 is
  `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`.

## Completed repository work

- Added an opt-in, schema-validated inference profile loader and an inactive
  Week 6 provisional baseline profile. It binds checkpoint SHA-256
  `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, exact
  `0=SMOKE` / `1=FIRE` mapping, `ultralytics_pt`, image size 640, confidence
  0.35, NMS IoU 0.70, and the provisional K/N and timing values. It is selected
  only through `FIREWATCH_RUNTIME_CONFIG`; the example `.env` entry is
  commented out.
- Added a Week 6 model-package JSON Schema and a Week 7/Week 6 integration
  contract covering provenance, runtime compatibility, gate state, explicit
  activation, and rollback. `event_gap_sec` is carried as metadata; it does not
  currently change live event grouping.
- Integrated the optional profile before camera-manager workers start and
  exposed model/Operating Point metadata. The detector checks configured hash,
  class mapping, backend, and device. Failed model replacement preserves the
  last known-good model; an explicit unavailable CUDA device fails instead of
  silently switching to CPU.
- Made default camera discovery/open use Media Foundation on Windows with
  OpenCV 5.0.0, avoiding the DirectShow native divide-by-zero observed for
  missing camera indices. Explicit backend preferences remain supported.
- Scoped pytest collection to maintained test directories, excluding archived
  `runs/` checkouts and environment folders that caused duplicate imports and
  collection of unrelated scripts. Added runtime-profile, model-rollback, and
  OpenCV 5 camera-backend tests; adjusted the Week 6 model-input fixture to use
  its own temporary protected root.

Key files: [runtime configuration](../../../src/runtime_config.py),
[detector](../../../src/detector.py), [camera manager](../../../src/camera_manager.py),
[baseline profile](../../../configs/runtime/week7_baseline_provisional.json),
[package schema](../../../configs/contracts/week6-model-package.schema.json), and
[integration contract](../../WEEK7_WEEK6_INTEGRATION_CONTRACT.md).

## Verification performed

| Check | Result | Evidence |
|---|---|---|
| Full maintained pytest suite | **792 passed, 6 skipped**, exit 0, Python 3.14.3 / pytest 8.2.1 | [full regression log](../../../reports/week7_completion_2026-12-06/full-regression-python314.log) |
| Week 7 target suite | **75 passed, 4 skipped**, exit 0, Python 3.9.13 / pytest 8.4.2 | [Week 7 test log](../../../reports/week7_completion_2026-12-06/targeted-week7-python39-final.log) |
| JSON and JSON Schema | Both files parse; both pass Draft 2020-12 schema validation | [schema check log](../../../reports/week7_completion_2026-12-06/json-schema-check.log) |
| Python compile check | `compileall` for changed runtime and test modules passed | [compile log](../../../reports/week7_completion_2026-12-06/compileall.log) |
| Baseline model smoke check | Model loaded and warmed on CPU; SHA and class map matched; `ultralytics_pt`, 640, 0.35 confidence, 0.70 NMS | [model smoke log](../../../reports/week7_completion_2026-12-06/baseline-model-smoke.log) |
| Local camera discovery | Four indices checked with OpenCV `CAP_MSMF`; all inactive / no signal | [camera scan log](../../../reports/week7_completion_2026-12-06/camera-scan.log) |
| Docker Compose file syntax | YAML parser accepted both configured services; this is not Docker Compose validation | [static YAML parse log](../../../reports/week7_completion_2026-12-06/compose-static-check.log) |
| `git diff --check` | Passed; Git emitted line-ending notices only | [diff check log](../../../reports/week7_completion_2026-12-06/diff-check.log) |

The six full-suite skips were: the Windows symlink fixture (privilege
unavailable), a Week 5 GPU handoff checkpoint absent from this machine, the
four-stream RTSP opt-in, and three hardware-performance opt-ins. The four
Week 7 target-suite skips were the four-stream RTSP opt-in and three
hardware-performance opt-ins. Targeted-test deprecation warnings are from
installed dependencies / existing Pydantic validator style; tests still pass.

## Not verified in this environment

- **Live RTSP and camera hardware:** no live RTSP source variables were
  configured; local camera indices 0–3 returned no signal. The four-stream
  integration test was not opted in.
- **Telegram:** no bot token or destination is configured. Telegram tests use
  mocks and prove only local behavior; no message was sent. The email notifier
  remains an optional unconfigured stub.
- **Docker and MediaMTX:** repository `Dockerfile` and `docker-compose.yml` were
  reviewed, but Docker CLI and a MediaMTX runtime are unavailable here. No
  compose validation, image build, service health check, or simulated RTSP test
  is claimed.
- **Performance and stability:** no camera/model hardware benchmark or
  two-hour run was performed. The Week 7 performance tests were skipped because
  hardware opt-in was not provided. The existing soak harness requires at
  least four sources and 7,200 seconds; it was not started without those
  sources. The model smoke check is not an FPS or latency benchmark.
- **Dashboard runtime:** existing dashboard tests passed, but the UI was not
  launched against cameras in this session.

The test logs and smoke evidence are under
[`reports/week7_completion_2026-12-06`](../../../reports/week7_completion_2026-12-06).
The Open Operating Point gate and Phase 3/Ablation eligibility are unchanged.
This report does not approve deployment or scientific activation.
