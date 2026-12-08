# FIREWATCH — WEEK 7 FINAL INTEGRATION & ACCEPTANCE

**Ngày:** 08/12/2026 · **Kết luận:** **PARTIAL**
**Candidate:** integration/week7-v23-final-latest
**Base:** origin/main dd83b70603bb9c4fa08f6345fa84429b7acce4eb
**Candidate:** `integration/week7-v23-final-latest` based on `dd83b706`; main remains unchanged.

## A. Git provenance

Remote `origin/main` advanced 16 commits during the initial work. The candidate first used `dd83b70603bb9c4fa08f6345fa84429b7acce4eb`, then incorporated newer `origin/main` `469992308dae646d37ae2036fb9741ec5338d02e` while clearing the unmerged upload paths.

| Item | Value |
|---|---|
| Preflight main | `6ced87ad7090d694f8e0bfc17aeface7581b1a2d` |
| Initial candidate base | `dd83b70603bb9c4fa08f6345fa84429b7acce4eb` |
| `origin/main` merged after initial commit | `469992308dae646d37ae2036fb9741ec5338d02e` |
| Candidate after final merge | 3 commits ahead of `origin/main` (optimization, handover, merge-resolution commits) |
| Optimization ref | `dacac7ae4e148476d5ceae740409e94430cb9521` |
| Main/optimization merge base | `5bebec60323445f3970b367fc8889eb4d314c1d0` |
| Candidate branch | `integration/week7-v23-final-latest` |
| Code-only patch | 10 paths; 653 additions, 78 deletions |
| Code-only patch SHA-256 | `9b1e30c8ed5bb57a1841f0d1255345f9f2d77c75fb57c4003040e668a1511fdb` |

Latest main already contains V2.3 via PR #9, so its 13 existing commits were not replayed. The candidate includes the one optimization commit `dacac7a` without conflicts. The first handover commit is a two-parent merge of initial main and the optimization commit. A later merge of `origin/main` `46999230` was resolved by keeping the tested candidate versions of the upload helper, tests, and UI, while preserving the incoming Week 8 reports. The Week 6 technical-closure branch (`b5cb5e3d`) was based on older files, so it was not merged wholesale. I applied the camera handle/backend fix from `ed2acb5f`, the legacy inference-lock fallback and optional FastAPI test guards from `3012dee6`, and the focused camera regression tests from `e44d85e4`; the fixture was adapted for the scheduler field in current main. The Week 6 human-review branch (`e1a48f2a`) is already included on main via PR #8. Other inventoried refs (`release/week6-engineering-selective`, `publish/week6-hardening`, and `sync/fix4-all-files-20261207`) were not merged. The earlier candidate based on `6ced87a` remains preserved and is not the handover branch. Main is unchanged.

## B. Integration and upload safety

- V2.3 runtime, scheduler, rollback, API, evaluator, and receipts were already on the latest main.
- The optimization profiler requires every camera to report `AI_HEALTHY` before soak measurement and records GPU, RAM, and inference telemetry.
- Four video upload flows use a shared helper with an extension allowlist, 200 MiB checks before buffer reads/writes, sanitized names and SHA-256 destinations, project-contained `uploads/`, temporary write plus fsync/atomic replace/cleanup, first-frame decode validation, and an 8K dimension limit.
- Invalid uploads are not selected as sources. Choosing or saving a file does not connect or change camera state. Six upload tests cover traversal, name collisions, extension, size, corrupt video, and frame dimensions.
- Selected camera lifecycle changes release failed `VideoCapture` handles and use `CAP_ANY` on POSIX. Legacy inference-lock fallback is retained; regression tests cover cancellation and Windows/POSIX backend selection.
- Runtime remains K=2/N=8. Week 6 K=3/N=8 remains `PROVISIONAL` and inactive. Timestamp-aware verification remains disabled by default; `event_gap_sec` remains metadata.
- Whitespace checks pass. The candidate patch contains no `.env`, model, video, cache, or file above 10 MiB.

## C. Task acceptance

| Task | Trạng thái | Bằng chứng | Blocker |
|---|---|---|---|
| 7.1 Controlled integration | IMPLEMENTED_NOT_VERIFIED | Latest-main candidate, selective fixes, targeted/full regression pass | Reviewer K/N parity confirmation remains open |
| 7.2 Soak 2 giờ / 4 RTSP | BLOCKED | Profiler có kiểm tra AI_HEALTHY đầu lượt | Thiếu MediaMTX/4 RTSP được cấp quyền; soak candidate 0 giây |
| 7.3 FPS / browser anti-lag | PARTIAL | Staging API/UI smoke and model load pass | Candidate GPU/ONNX and real-browser Display FPS not measured |
| 7.4 Camera thật / reconnect | BLOCKED | UI và camera lifecycle tests pass | Không có camera/RTSP thật được cấp quyền |
| 7.5 Telegram / GPS / email | BLOCKED | Gate và receipt lịch sử đã đối chiếu | Telegram DEFERRED_BY_USER; GPS/email chưa xác minh |
| 7.6 Docker / ONNX cross-machine | BLOCKED | Receipt staging lịch sử đã đối chiếu provenance | Docker, ONNX Runtime, máy thứ hai và artifact phù hợp đều thiếu |
| 7.7 Full regression / MT5 | PARTIAL | 870 collected; 859 passed, 11 skipped | MT5 operational evidence incomplete |

## D. Hiệu năng

Candidate chưa có benchmark hợp lệ. Các số dưới đây thuộc receipt V2.3 lịch sử trên revision/fixture khác; **không phải kết quả candidate**.

| Cấu hình lịch sử | Slowest FPS | Coverage | p95 |
|---|---:|---:|---:|
| CUDA, 4 camera | 23.930 | 79.96% | khoảng 63 ms |
| ONNX CPU, 4 camera | 14.553 | 48.54% | khoảng 62.33 ms |
| CUDA, 9 camera | 24.004 | Chưa chốt | Chưa chốt |
| ONNX CPU, 9 camera | 5.771 | Chưa chốt | Chưa chốt |

Candidate GPU/ONNX FPS, capture/display FPS, coverage, p50/p95/p99 đều NOT_RUN. Smoke chỉ load model, không inference. Host có RTX 3050 Laptop GPU 4 GiB, driver 621.01; CUDA có trong Python 3.9/Torch 2.5.1+cu121 nhưng source yêu cầu Python >=3.10. Môi trường test Python 3.14.3/Torch 2.13.0+cpu không có CUDA. FFmpeg/ffprobe có; Docker, MediaMTX, ONNX Runtime, Chrome/Edge không có.

## E. Stability and smoke

- Candidate soak: 0 seconds and 0 RTSP cameras; historical soak evidence refers to a different source SHA.
- Real reconnect, browser FPS, worker trend, and VRAM were not measured.
- Current staging smoke (`20261208T101847Z`), run against the same code-only patch SHA: two Streamlit agent snapshots are `ready`; the camera page shows the MP4/AVI/MOV/MKV uploader and 200 MiB limit; embedded `/health` is `ok`; PyTorch CPU loaded the model; SQLite `PRAGMA integrity_check` is `ok`.
- No cameras were connected and no alerts were sent. The Streamlit/API process was stopped after assertions. This was an API/UI-state smoke, not a real-browser test.
- Browser Display FPS remains `NOT_RUN`; Chrome and Edge are unavailable.

## F. Regression

Environment: Windows 11, Python 3.14.3, pytest 8.2.1, OpenCV 5.0.0, Streamlit 1.67.0, Torch 2.13.0+cpu. All runs below use code-only candidate patch SHA `9b1e30c8ed5bb57a1841f0d1255345f9f2d77c75fb57c4003040e668a1511fdb`.

| Run | Result | Exit |
|---|---|---:|
| `20261208T100000Z` - collect-only | 870 tests collected in 7.73s | 0 |
| `20261208T095800Z` - camera lifecycle/backend, Telegram optional-dependency guards, upload safety | 33 passed in 3.81s | 0 |
| `20261208T100100Z` - full `pytest -ra` | 859 passed, 11 skipped, 0 failed; 132.72s | 0 |
| `20261208T103100Z` - post-merge targeted regression | 33 passed in 3.88s | 0 |

The 11 skips are due to three absent D-Fire/VN data fixtures, missing ONNX model, unavailable CUDA/candidate model in the Python 3.14 CPU environment, Windows symlink privilege, missing Strategy C checkpoint, opt-in four-stream RTSP, and three opt-in hardware benchmarks. The full run reported 65,447 warnings, mostly pytest-asyncio deprecations with some Pydantic/WebSockets warnings. After merging the newer main ref and resolving upload conflicts, the affected 33-test set passed again in `20261208T103100Z`.

## G. Scientific integrity

Scientific Gate **BLOCKED**; phase_3_eligible **false**; Operating Point **PROVISIONAL**; official FAR **null**; detection accuracy **BLOCKED_PROVENANCE**; MT5 **PARTIAL**. Receipt readiness có source IDs rỗng và accuracy null. Không chạy Phase 3/ablation, tạo Ground Truth, đổi dataset split, checkpoint, Operating Point hoặc gate.

Smoke load best.pt SHA b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f. Profile Tuần 6 là opt-in khác, SHA checkpoint f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6, K=3/N=8; không được nạp.

Final Gate cũ ghi Telegram DEFERRED_BY_USER; closure receipt cũ ghi USER_CONFIRMED nhưng thiếu event_id, camera_id, thời điểm gửi/nhận và latency. Closure receipt báo soak 7,200 giây trên SHA cd404ea4...; Docker receipt báo staging pass trên source 1805836e... và model 4b8db0e5.... Các claim này không phải acceptance của candidate.

## H. Blocker và việc cần người

**P0 — Scientific Gate:** hoàn tất review provenance/ground truth và protocol trước accuracy/FAR hoặc Phase 3.

**P1 — Vận hành:** cấp bốn RTSP hoặc MediaMTX, CUDA Python >=3.10; chạy soak 7,200 giây; đo GPU/CPU/browser FPS; reconnect camera thật; Docker/ONNX và máy thứ hai.

**P1 — Parity:** reviewer xác nhận runtime K=2/N=8 và research K=3/N=8 trước khi công bố parity Tuần 6/7.

**P1 — Thông báo:** nếu được phép, cấp Telegram test scope và xác minh receipt máy đọc được; cấp GPS/location được phép, SMTP/recipient để test email. Lượt này không gửi ra ngoài.

**P2 - Handover:** the tested change is committed on the isolated candidate branch; it is not pushed or merged to main.

## I. Handover

- Acceptance report: `deliverables/week7-final/WEEK7_FINAL_ACCEPTANCE.md`
- Receipt: `deliverables/week7-final/WEEK7_FINAL_ACCEPTANCE_RECEIPT.json`
- Code-only patch: `runs/week7-final/20261208T100100Z/candidate-source.patch`
- Current test and smoke logs/artifacts are under `runs/week7-final/20261208T095800Z`, `20261208T100000Z`, `20261208T100100Z`, `20261208T101847Z`, and `20261208T103100Z`.
- The change is committed on `integration/week7-v23-final-latest` per the user's request. It is not pushed or merged to main; main remains unchanged.

Candidate code-only patch SHA-256: `9b1e30c8ed5bb57a1841f0d1255345f9f2d77c75fb57c4003040e668a1511fdb`.
