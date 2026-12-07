# FireWatch Week 6 · Recovery commit readiness

**Quyết định đề xuất ngày 30/11/2026 (UTC+7).** Xin duyệt một commit gồm **7 file kỹ thuật** để review trên nhánh recovery. Snapshot `0275afeb` cộng đúng 7 file này đạt **14 test PASS** và hai CLI smoke PASS. Toàn bộ index recovery hiện tại lỗi collection do thiếu tooling Review Center. Trạng thái của gói đề xuất là **TESTED, chờ phê duyệt commit và push**. Nghiệm thu khoa học vẫn **BLOCKED**.

## 1. Branch, HEAD và lệnh Git đã chạy

Kiểm tra tại `D:\FIREWATCH_WEEK6_CLEAN_20261129`. Báo cáo này nằm tại `D:\DACN_NCKH\reports\audits\week6\RECOVERY_COMMIT_READINESS.md`, ngoài worktree và ngoài danh sách commit đề xuất.

| Lệnh | Exit | Kết quả |
|---|---:|---|
| `git branch --show-current` | 0 | `recovery/week6-clean-20261129` |
| `git rev-parse HEAD` | 0 | `0275afeb5456428fe88ea9ca71021404f7ad8a67`, khớp HEAD yêu cầu |
| `git status --short --untracked-files=all` | 0 | 30 added staged, 1 modified staged, 1 modified unstaged, 7 untracked. Danh sách đầy đủ ở mục 2. |
| `git diff --stat` | 0 | `.gitattributes`, 1 file, 1 dòng thêm |
| `git diff --cached --stat` | 0 | 31 file, 2.879 dòng thêm, 11 dòng xóa. Số dòng theo từng file ở mục 2. |
| `git diff --check` | 0 | Không báo lỗi whitespace trong diff unstaged. |
| `git diff --cached --check` | 0 | Không báo lỗi whitespace trong diff staged. |
| `git merge-base fix-4 HEAD` | 0 | `0275afeb5456428fe88ea9ca71021404f7ad8a67` |
| `git rev-list --left-right --count fix-4...HEAD` | 0 | `6 0`, nhánh main cục bộ đi trước 6 commit. |
| `git rev-parse refs/remotes/origin/fix-4` | 0 | `0275afeb5456428fe88ea9ca71021404f7ad8a67` theo ref đang lưu cục bộ. |

`origin` trỏ tới GitHub. Upstream hiện đặt `origin/fix-4`. Trạng thái ref recovery trên GitHub chưa được kiểm tra qua mạng trong lượt này. Lệnh dự kiến ở mục 8 chỉ định rõ ref đích recovery.

## 2. Toàn bộ thay đổi đã đọc

Đã đọc diff từng file staged, diff `.gitattributes` và nội dung đầy đủ của 7 file untracked. `A` là thêm trong index, `M` là sửa trong index, ` M` là sửa ở working tree, `??` là untracked. Cột dòng sử dụng thống kê Git. Với untracked, cột ghi số dòng nội dung đọc.

| Git | Loại | File | Dòng | Quyết định đề xuất |
|---|---|---|---:|---|
| `A` | Config | `configs/week6/ablation_extensions_blocked.json` | +55 | Hoãn cùng runner và protocol review. |
| `A` | Config | `configs/week6/mt2_models.json` | +92 | Hoãn cùng launcher B2, template R18 và rule LF theo file. |
| `A` | Config | `configs/week6/mt4_recovery.json` | +64 | Hoãn tới review protocol và corpus MT4. |
| `A` | Config | `configs/week6/real_camera.template.json` | +16 | Hoãn cùng gói camera. |
| `A` | Config | `configs/week6/review_assets.template.json` | +5 | Hoãn cùng Review Center. |
| `A` | Config | `configs/week6/rtdetr_r18_firewatch.template.yml` | +21 | Hoãn cùng gói R18. |
| `M` | Source · runner | `scripts/run_week6_ablation.py` | +54 / −11 | Hoãn để hòa giải hành vi với main. |
| `A` | Tooling · camera | `scripts/week6/accept_cameras.py` | +120 | Hoãn cùng runtime, tài liệu và test camera. |
| `A` | Tooling · training | `scripts/week6/b2_resumable.py` | +125 | Hoãn tới kiểm thử train/resume riêng trên fixture được duyệt. |
| `A` | Tooling · benchmark | `scripts/week6/bench_rtsp.py` | +512 | Hoãn tới khi phụ thuộc bên ngoài và đường dẫn runtime được pin. |
| `A` | Tooling · evidence | `scripts/week6/build_error_cards.py` | +94 | Hoãn cùng review provenance và tài sản riêng. |
| `A` | Tooling · CLI | `scripts/week6/check_negative_cohort.py` | +18 | **Đề xuất commit.** |
| `A` | Tooling · replay | `scripts/week6/export_event_replay.py` | +152 | Hoãn cùng runner và replay loader. |
| `A` | Tooling · RTSP | `scripts/week6/mediamtx_loopback.py` | +83 | Hoãn cùng benchmark và runtime MediaMTX. |
| `A` | Tooling · CLI | `scripts/week6/prepare_model_inputs.py` | +76 | **Đề xuất commit.** |
| `A` | Tooling · QA | `scripts/week6/prepare_qa.py` | +38 | Hoãn cùng tài liệu QA và xác minh layout, fixture, HEAD. |
| `A` | Tooling · QA | `scripts/week6/regenerate_rtsp_source.py` | +19 | Hoãn cùng gói fixture RTSP. |
| `A` | Tooling · R18 | `scripts/week6/smoke_rtdetr_r18.py` | +63 | Hoãn tới khi revision và môi trường upstream được pin và test. |
| `A` | Source · alert | `scripts/week6/staging_alerts.py` | +81 | Hoãn cùng camera và staging. |
| `A` | Tooling · alert | `scripts/week6/verify_alert_loopback.py` | +148 | Hoãn cùng gói runtime RTSP. |
| `A` | Source | `src/week6_ablation_replay.py` | +105 | Hoãn cùng runner và exporter. |
| `A` | Source | `src/week6_cohort.py` | +201 | **Đề xuất commit.** |
| `A` | Source | `src/week6_event_metrics.py` | +146 | **Đề xuất commit.** |
| `A` | Tests | `tests/test_week6_ablation_schema.py` | +38 | Hoãn cùng runner và schema resume. |
| `A` | Tests | `tests/test_week6_b2_training_gate.py` | +38 | Hoãn cùng launcher B2. |
| `A` | Tests | `tests/test_week6_camera_acceptance.py` | +50 | Hoãn cùng camera và dispatcher. |
| `A` | Tests | `tests/test_week6_cohort.py` | +119 | **Đề xuất commit.** |
| `A` | Tests | `tests/test_week6_cohort_review.py` | +60 | Hoãn cùng tooling Review Center hiện untracked. |
| `A` | Tests | `tests/test_week6_event_metrics.py` | +63 | **Đề xuất commit.** |
| `A` | Tests | `tests/test_week6_model_inputs.py` | +50 | **Đề xuất commit.** |
| `A` | Tests | `tests/test_week6_review_workflow.py` | +173 | Hoãn cùng tooling Review Center hiện untracked. |
| ` M` | Config · Git | `.gitattributes` | +1 | Hoãn để review cùng `configs/week6/mt2_models.json`. Rule hiện có trong working tree đã được phê duyệt trước đó. |
| `??` | Documentation | `docs/week6_integrated_workflow.md` | 41 | Hoãn vì mô tả cả Review Center, QA, replay và training. |
| `??` | Documentation | `docs/week6_real_camera_acceptance.md` | 14 | Hoãn cùng gói camera. |
| `??` | Documentation | `docs/week6_rtdetr_setup.md` | 7 | Hoãn cùng gói R18 và revision được pin. |
| `??` | Tooling · review | `tools/week6_review/catalog.py` | 59 | Hoãn cùng Review Center và test phụ thuộc. |
| `??` | Tooling · review | `tools/week6_review/cohort_catalog.py` | 65 | Hoãn cùng Review Center và test phụ thuộc. |
| `??` | Tooling · review | `tools/week6_review/index.html` | 123 | Hoãn cùng Review Center và test phụ thuộc. |
| `??` | Tooling · review | `tools/week6_review/review_center.py` | 401 | Hoãn cùng các module, UI và test phụ thuộc. |

**Dataset, checkpoint, artifact, log · 0 mục** trong danh sách staged, unstaged và untracked không ignored của recovery. Báo cáo audit mới ở worktree main cũng nằm ngoài gói đề xuất.

## 3. Danh sách chính xác đề xuất commit

| File | Lý do | Git blob trong index |
|---|---|---|
| `scripts/week6/check_negative_cohort.py` | CLI preflight đọc context và gọi `src.week6_cohort`. | `f9248aaa2f315092850298b7bf0b6e98375a9141` |
| `scripts/week6/prepare_model_inputs.py` | Chuẩn bị metadata YOLO/COCO Train/Val từ release và receipt được cung cấp. Kiểm SHA ảnh/nhãn và đường dẫn. | `22461c1fec2fb035b41ac61d00a2e9ad6833e896` |
| `src/week6_cohort.py` | Kiểm chữ ký approval, identity/split và khoảng exposure. Trả kết quả preflight. | `4e9dc90140c94f7aa370d0646b1116f7f1b744b0` |
| `src/week6_event_metrics.py` | Chấm điểm event trên observation và stream đã cấp. Dùng `src.event_eval` đã có ở HEAD. | `91806d1ed4c20c17fc102f9b2a171bf4f441e7d1` |
| `tests/test_week6_cohort.py` | Sáu ca dùng khóa giả lập để kiểm signature, split, source và exposure. | `f44b7537bebe49480921c2b493714098151b02d7` |
| `tests/test_week6_event_metrics.py` | Bảy ca synthetic cho event matching, exposure và nhất quán PTS. | `d949ce2a2fa90f7084ce7f97494c143c13cad9be` |
| `tests/test_week6_model_inputs.py` | Một ca synthetic kiểm approval, tách Test, YOLO labels và COCO metadata. | `a4cf79255a73d56e31d7fa1686851353f36af740` |

Tất cả 7 path khớp blob index với `git hash-object --path=<path> -- <path>` sau bộ lọc Git. `git diff --quiet -- <7 path>` exit `0`. Snapshot thử nghiệm dùng code nguồn tracked tại HEAD và chỉ áp 7 blob trên, không dùng config hoặc file tooling từ nhóm hoãn. Dependency ngoài cho test là pytest, Pillow, Ultralytics và `ssh-keygen`. Adapter chạy thật cần release/approval/protocol cung cấp riêng. Phần kiểm chữ ký cần trusted signer list đã pin và binary OpenSSH hỗ trợ ký/xác minh.

## 4. Các mục giữ ngoài commit đầu tiên

- **24 file staged còn lại, 1 file unstaged và 7 file untracked** ghi rõ theo từng path ở mục 2. Quyết định là giữ tại worktree hiện tại, để review ở gói phù hợp. Hai test về Review Center và các file tooling phải được đánh giá cùng nhau.
- Giữ ngoài commit các GT, split, manifest và Gate receipt đang dùng, checkpoint/weights, video và ảnh review, log và outputs trong `runs/`, SQLite review, credential store, URL/token thật, file `.env`, wheelhouse và tài liệu nội bộ chưa duyệt công bố. Giữ cả ba báo cáo untracked hiện có và báo cáo này tại main.

## 5. Secrets, thông tin cá nhân, file lớn và ignore rules

- Cả **39 file** trong phạm vi thay đổi recovery đọc được dưới dạng UTF-8, không có byte NUL. Tổng payload **208.608 byte** gồm staged **155.827**, unstaged **1.296**, untracked **51.485**. File lớn nhất là `scripts/week6/bench_rtsp.py`, **27.636 byte**. Không có file nhị phân hoặc payload dữ liệu trong danh sách thay đổi.
- Rà private-key header, token GitHub/AWS/JWT, secret literal, credentials trong URL, email literal, đường dẫn cục bộ, tên người và dữ liệu liên hệ. Không phát hiện credential thực hoặc PII trong 39 file. Một giá trị token được scanner đánh dấu là passphrase tổng hợp ở `tests/test_week6_review_workflow.py:32`. Các hit đường dẫn còn lại là URL tài liệu, localhost, biến môi trường, cú pháp thời gian hoặc đường dẫn runtime. Các template camera/review dùng placeholder. Kết luận giới hạn trong 39 file đã kiểm.
- `.gitignore` bảo vệ `.env`, negative media, SQLite và nhiều run outputs theo scope. `git check-ignore` xác nhận các ví dụ `.env`, `datasets/negative_videos/private.mp4`, `tools/week6_review/private.sqlite3`, `runs/benchmarks/week6/engine.bin` và `runs/benchmarks/week6/example.log`. Tên giả định `tools/week6_review/local_access.json` và một `.pt` ở root chưa có rule tương ứng. Vì vậy việc chọn file dùng allowlist từng path.
- `.gitattributes` vẫn bảo vệ `events.jsonl` bằng `-text` và các ngoại lệ evidence hiện có. Rule mới `configs/week6/mt2_models.json text eol=lf` chỉ hiện ở working tree. File JSON có `i/lf`, `w/lf`. `git diff --quiet` và `git diff --cached --quiet` cho `.gitignore`, `data`, `datasets`, `runs`, `configs/experiments` và `configs/research` đều exit `0`. GT và manifest âm tính hiện hữu trong recovery khớp các hash đã ghi nhận trong audit trước. Gate receipt ở main vẫn `BLOCKED`, `phase_3_eligible=false`.

## 6. Test thực tế và phạm vi

Windows, Python 3.10.11, pytest 9.2.0. Chạy với venv chính trên snapshot tạm, disable pytest cache và plugin autoload, đặt output và các cache thư viện dưới thư mục tạm. Dùng dữ liệu tổng hợp. Lượt chọn 7 file chạy ngoài sandbox để OpenSSH tạo được khóa giả lập. Lượt Review Center dùng FFmpeg 9.0.2 trong venv và HTTP localhost.

Các lệnh dưới đây dùng `<scratch>` cho đường dẫn tạm đã được tạo riêng trong từng lượt. Đối số test ghi theo lệnh thực tế.

```text
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -q -ra --tb=short -p no:cacheprovider --basetemp <scratch> tests/test_week6_ablation_schema.py tests/test_week6_b2_training_gate.py tests/test_week6_camera_acceptance.py tests/test_week6_cohort.py tests/test_week6_cohort_review.py tests/test_week6_event_metrics.py tests/test_week6_model_inputs.py tests/test_week6_review_workflow.py
```

Index đầy đủ **FAIL collection, exit 2, 0,95 s**. `test_week6_cohort_review.py` và `test_week6_review_workflow.py` đều lỗi `ModuleNotFoundError: tools`.

```text
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -q -ra --tb=short -p no:cacheprovider --basetemp <scratch> tests/test_week6_ablation_schema.py tests/test_week6_b2_training_gate.py tests/test_week6_camera_acceptance.py tests/test_week6_event_metrics.py tests/test_week6_model_inputs.py
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -q -ra --tb=short -p no:cacheprovider --basetemp <scratch> tests/test_week6_cohort_review.py tests/test_week6_review_workflow.py
```

Tập độc lập trong index **12 PASS, exit 0, 6,34 s**. Hai module review với 4 file tooling untracked sao bổ sung vào snapshot riêng **10 PASS, exit 0, 9,89 s**. Kết quả thứ hai áp dụng cho snapshot đã bổ sung tooling.

```text
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m pytest -q -ra --tb=short -p no:cacheprovider --basetemp <scratch> tests/test_week6_cohort.py tests/test_week6_event_metrics.py tests/test_week6_model_inputs.py
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m scripts.week6.check_negative_cohort --help
D:\DACN_NCKH\.venv\Scripts\python.exe -B -m scripts.week6.prepare_model_inputs --help
```

**Đúng gói 7 file đề xuất trên HEAD** đạt **14 PASS, exit 0, 6,18 s**. Hai lệnh CLI `--help` đều **PASS, exit 0**. Các tập test có ca trùng nhau, nên số PASS được báo theo từng lượt. Camera/staging thật, B2 training/resume, R18, benchmark dài, Phase 3 và scientific ablation đều `NOT_RUN` trong lượt chuẩn bị commit này.

## 7. Rủi ro còn tồn tại

1. **Toàn bộ index sẽ kéo theo 24 file ngoài phạm vi.** `git commit` mặc định lấy cả 31 mục staged. Gói được đề xuất dùng `git commit --only` với 7 path đã kiểm blob.
2. **Upstream hiện là `origin/fix-4`.** Push dùng refspec rõ ràng tới `refs/heads/recovery/week6-clean-20261129`, sau khi kiểm tra ref GitHub và commit tạo ra. Nếu ref đích có lịch sử khác, dừng để đối chiếu.
3. **Runner ablation có hai thay đổi song song.** Audit trước đã xác nhận 2/7 test main fail trên runner recovery, liên quan đến guard trục event và resume đổi plan. Recovery và main còn dùng schema output khác nhau. Hoãn runner/exporter cho tới khi chốt hành vi và chạy regression tương thích.
4. **Tooling review và runtime ngoài repo.** Index riêng đang fail collection. Camera/alert cần tài sản runtime pin và endpoint được duyệt. R18 cần checkout upstream đã pin. Review Center cần phê duyệt phạm vi tooling, tài liệu, quyền sử dụng ảnh và fixture trước khi đề xuất gói tiếp theo.
5. **Gate và provenance khoa học.** Review commit này chỉ xét kỹ thuật. Gate vẫn `BLOCKED`, và hồ sơ 60 ứng viên vẫn còn xung đột về checkpoint lịch sử theo audit trước. Không có dữ liệu hoặc thao tác Gate trong bảy path đề xuất.

## 8. Lệnh dự kiến sau khi người dùng phê duyệt

**Nội dung commit đề xuất** `feat(week6): add cohort preflight, event metrics, and model input checks`.

Sau khi được duyệt, kiểm tra lại branch, HEAD và từng blob ở mục 3. Dừng nếu path trong allowlist có unstaged diff, trạng thái khác bản đã review hoặc ref đích trên GitHub có lịch sử khác. Source của `git commit --only` là working tree ở các path được nêu, nên bước kiểm blob sau bộ lọc Git là bắt buộc trước commit theo phương án này.

```powershell
$recoveryPath = 'D:\FIREWATCH_WEEK6_CLEAN_20261129'
$reviewFiles = @(
    'scripts/week6/check_negative_cohort.py',
    'scripts/week6/prepare_model_inputs.py',
    'src/week6_cohort.py',
    'src/week6_event_metrics.py',
    'tests/test_week6_cohort.py',
    'tests/test_week6_event_metrics.py',
    'tests/test_week6_model_inputs.py'
)

git -C $recoveryPath branch --show-current
git -C $recoveryPath rev-parse HEAD
git -C $recoveryPath diff --quiet -- @reviewFiles
git -C $recoveryPath ls-remote --heads origin refs/heads/recovery/week6-clean-20261129

git -C $recoveryPath commit --only -m 'feat(week6): add cohort preflight, event metrics, and model input checks' -- @reviewFiles
git -C $recoveryPath diff-tree --no-commit-id --name-status -r HEAD
git -C $recoveryPath status --short --untracked-files=all

git -C $recoveryPath push --dry-run origin HEAD:refs/heads/recovery/week6-clean-20261129
git -C $recoveryPath push origin HEAD:refs/heads/recovery/week6-clean-20261129
```

Giữa bước commit và push cần xác nhận commit có đúng 7 file, parent đúng `0275afeb`, và các mục ngoài gói vẫn còn trong worktree/index như trước. Các lệnh commit, push và thay đổi index chưa được thực hiện. Báo cáo dừng tại đây để chờ người dùng duyệt danh sách, nội dung commit và đích push.
