# FireWatch Week 6 · Chuyển chọn lọc sang `fix-4`

**Kết luận ngày 30/11/2026 (UTC+7) · READY cho chuyển chọn lọc sau phê duyệt.** Bảy Git blob trong index recovery khớp báo cáo nguồn. Cả bảy path đều mới đối với `fix-4`. Patch chọn lọc kiểm tra áp dụng thành công, và snapshot đúng HEAD `fix-4` cộng bảy file đạt **14 test PASS**. Snapshot bổ sung hai thay đổi Python hiện có của main đạt **21 test PASS**. Chưa chuyển file, stage hoặc commit.

Nguồn phạm vi là [RECOVERY_COMMIT_READINESS.md](RECOVERY_COMMIT_READINESS.md), mục 3. Repo `vietmaiquoc2k5-max/DACN_NCKH`. Commit message dự kiến là `feat(week6): add cohort preflight, event metrics, and model input checks`.

## 1. HEAD, status và quan hệ hai nhánh

| Worktree | Branch và HEAD | `git status --short --untracked-files=all` tại đầu audit | `git diff --stat` | `git diff --cached --stat` |
|---|---|---|---|---|
| `D:\DACN_NCKH` | `fix-4` · `81ba629b061edc80d3743960b33fd9386a4ff9f8` | 0 staged, 2 unstaged, 4 báo cáo untracked | 2 file Python, +72 / −17 | Trống |
| `D:\FIREWATCH_WEEK6_CLEAN_20261129` | `recovery/week6-clean-20261129` · `0275afeb5456428fe88ea9ca71021404f7ad8a67` | 30 added và 1 modified staged, 1 unstaged, 7 untracked | `.gitattributes`, +1 | 31 file, +2.879 / −11 |

`git branch --show-current`, `git rev-parse HEAD`, `git status --short --untracked-files=all`, hai lệnh `diff --stat` và hai lệnh `diff --check` đều exit `0` trên mỗi worktree. Git hiện cảnh báo LF → CRLF cho hai thay đổi Python của main.

- **Main unstaged** gồm `scripts/run_week6_ablation.py` và `tests/test_week6_ablation_execution_guard.py`. Bốn báo cáo untracked đầu audit là `reports/audits/PROJECT_PROGRESS_AND_WEEK6_ACCEPTANCE_AUDIT.md` và `RECOVERY_COMMIT_READINESS.md`, `WEEK6_FINAL_ACCEPTANCE_AND_REMAINING_BLOCKERS.md`, `WEEK6_REPRODUCIBILITY_EVIDENCE_CLOSURE.md` dưới `reports/audits/week6/`. Báo cáo mới này bổ sung một tệp untracked ở main.
- **Recovery staged** gồm 6 config, 14 script (13 thêm và 1 sửa runner), 3 source và 8 test. Toàn bộ path có trong [báo cáo nguồn](RECOVERY_COMMIT_READINESS.md). Recovery có `.gitattributes` unstaged với rule LF cho `configs/week6/mt2_models.json`. Bảy untracked gồm ba docs trong `docs/` và bốn file trong `tools/week6_review/`.
- `git merge-base fix-4 recovery/week6-clean-20261129` trả `0275afeb5456428fe88ea9ca71021404f7ad8a67`. `git rev-list --left-right --count fix-4...recovery/week6-clean-20261129` trả **6 / 0**. Có sáu commit phía main, từ `49e62b2e` đến merge `81ba629b`. Recovery HEAD là tổ tiên của main và bảy file đang ở index recovery. Chưa có commit nguồn riêng để cherry-pick.
- `fix-4` ahead **6**, behind **0** so với ref cục bộ `origin/fix-4` ở `0275afeb`. Kiểm tra này dùng các ref có sẵn trên đĩa.

## 2. Đối chiếu chính xác 7 file

Mọi file dưới đây là `A` trong index recovery, vắng ở recovery HEAD và vắng ở cả HEAD, index, working tree `fix-4`. Đọc byte từ từng index blob, đối chiếu SHA Git với báo cáo nguồn, parse AST Python và xác nhận working tree recovery cho cùng blob sau bộ lọc Git. Vì path đích mới, chuyển chọn lọc chỉ tạo các file được nêu và không thay file đích hiện có.

| Path | Git blob nguồn | Kết quả đối chiếu và dependency |
|---|---|---|
| `scripts/week6/check_negative_cohort.py` | `f9248aaa2f315092850298b7bf0b6e98375a9141` | **Thêm mới**. CLI `-m` import `from_context`, `load` từ `src.week6_cohort` trong cùng gói. CLI `--help` PASS. Runtime cần signed context cấp riêng. |
| `scripts/week6/prepare_model_inputs.py` | `22461c1fec2fb035b41ac61d00a2e9ad6833e896` | **Thêm mới**. Dùng Pillow và thư viện chuẩn. Release, approval, protocol, data root, output là đối số. Test adapter và CLI `--help` PASS. |
| `src/week6_cohort.py` | `4e9dc90140c94f7aa370d0646b1116f7f1b744b0` | **Thêm mới**. Python chuẩn và `ssh-keygen` có hỗ trợ ký/xác minh. Tính exposure, kiểm chữ ký và trả receipt preflight. Sáu test synthetic PASS. |
| `src/week6_event_metrics.py` | `91806d1ed4c20c17fc102f9b2a171bf4f441e7d1` | **Thêm mới**. Import `src.event_eval` có sẵn trên `fix-4`, gồm event/frame types, matching và tạo event từ frame. Bảy test synthetic PASS. |
| `tests/test_week6_cohort.py` | `f44b7537bebe49480921c2b493714098151b02d7` | **Thêm mới**. Dùng pytest, `ssh-keygen`, và module cohort trong gói. Fixture ký tài liệu và clip giả lập trong thư mục tạm. |
| `tests/test_week6_event_metrics.py` | `d949ce2a2fa90f7084ce7f97494c143c13cad9be` | **Thêm mới**. Dùng pytest, event API tracked và module scorer trong gói. Coverage gồm matching, exposure, bounds và PTS. |
| `tests/test_week6_model_inputs.py` | `a4cf79255a73d56e31d7fa1686851353f36af740` | **Thêm mới**. Dùng Pillow và `ultralytics.data.utils`, kiểm metadata từ ảnh/nhãn giả lập và cách tách Test. |

Patch chỉ gồm **7 file, +673 dòng, 37.463 byte**. SHA-256 `c457071d1b722e9701a0833586012e2129fb3d5ac5feddf44af708a449d0af21`. `git apply --stat -` và `git apply --check --index -` với byte patch này trên `fix-4` đều exit `0`. Lượt check đọc patch qua stdin và dừng trước áp dụng.

## 3. Dependency và rủi ro

- **Dependency tracked:** `src/event_eval.py`, `src/temporal_verifier.py`, `src/temporal_features.py`, `src/config.py`, `requirements.txt`, `requirements-training.txt`, `.gitattributes` và `.gitignore` có cùng blob ở hai HEAD và khớp working tree `fix-4` sau bộ lọc Git. Bảy path mới có `filter`, `text`, `eol` đều `unspecified` theo thuộc tính hiện tại. Rule LF unstaged của recovery chỉ áp dụng cho `configs/week6/mt2_models.json`, ngoài gói này.
- **Dependency ngoài:** Test dùng Python 3.10.11, pytest 9.2.0, Pillow, Ultralytics và OpenSSH. Cohort thật cần signer policy đã pin, signed context và evidence ngoài commit. Adapter thật cần release/approval/protocol hợp lệ cùng output mới ngoài workspace nghiên cứu. Snapshot `fix-4` + bảy blob không cần bất kỳ file cấu hình hoặc Review Center nào từ nhóm hoãn.
- **Thay đổi main đang làm dở:** Runner ablation và test guard unstaged nằm ngoài allowlist. Gói này cũng để lại recovery runner, replay exporter, Review Center, config và docs ngoài phạm vi áp dụng. Việc đưa thêm runner recovery sẽ mở lại vấn đề tương thích guard/resume từ audit trước.
- **Dữ liệu khoa học:** Patch chỉ chứa bảy file Python. Gate receipt được đọc tại main vẫn `BLOCKED`, `phase_3_eligible=false`. Test dùng fixture, kể cả ca kiểm loại Test khỏi luồng adapter. Việc chạy dữ liệu thật, inference, training và scientific ablation ở trạng thái `NOT_RUN`.

## 4. Regression đã chạy và cần chạy sau khi chuyển

Dựng snapshot tạm bằng các source tracked ở **HEAD `fix-4`**, sau đó thêm đúng 7 blob từ index recovery. Dùng venv chính, tắt ghi bytecode, cache pytest và plugin autoload. Fixture chữ ký OpenSSH chạy ngoài sandbox trong thư mục tạm vì Windows sandbox chặn tạo khóa giả lập ở lượt audit trước. Không ghi kết quả test vào worktree.

| Phạm vi | Kết quả |
|---|---|
| HEAD `fix-4` + đúng 7 blob. Chạy `test_week6_cohort.py`, `test_week6_event_metrics.py`, `test_week6_model_inputs.py`. | **14 PASS**, exit `0`, 9,27 s. |
| `python -B -m scripts.week6.check_negative_cohort --help` và `python -B -m scripts.week6.prepare_model_inputs --help` trên snapshot. | **2 PASS**, exit `0` từng lệnh. |
| Cùng snapshot cộng đúng hai file Python unstaged của main. Chạy thêm `test_week6_ablation_execution_guard.py`. | **21 PASS**, exit `0`, 7,82 s. |

Sau khi chuyển, chạy lại trên `fix-4` với thư mục output tạm và đúng venv. Nếu fixture OpenSSH lỗi phân quyền Windows, ghi riêng kết quả setup và chạy lại trong môi trường đã được cấp quyền cho fixture. Các bài test kỹ thuật không cần mở Gate.

```powershell
$tempBase = Join-Path ([System.IO.Path]::GetTempPath()) ('fw-fix4-tests-' + [guid]::NewGuid())
[System.IO.Directory]::CreateDirectory($tempBase) | Out-Null
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:YOLO_CONFIG_DIR = Join-Path $tempBase 'yolo'
$env:MPLCONFIGDIR = Join-Path $tempBase 'mpl'
$env:XDG_CACHE_HOME = Join-Path $tempBase 'cache'
& 'D:\DACN_NCKH\.venv\Scripts\python.exe' -B -m pytest -q -ra --tb=short -p no:cacheprovider --basetemp (Join-Path $tempBase 'pytest') tests/test_week6_cohort.py tests/test_week6_event_metrics.py tests/test_week6_model_inputs.py tests/test_week6_ablation_execution_guard.py
```

## 5. Phương án chuyển và lệnh dự kiến

**Đề xuất dùng patch 7 path từ index recovery.** Phù hợp với trạng thái hiện tại vì các file đã nằm trong index, chưa có commit nguồn riêng và main có thay đổi ngoài gói. Trước khi áp dụng, đối chiếu lại branch, HEAD, bảy blob và trạng thái main. Dừng nếu index đích có mục khác, nếu một path đích đã xuất hiện hoặc nếu patch khác hash đã kiểm. Dùng file patch tạm do Git ghi trực tiếp để giữ nguyên chuỗi byte trên PowerShell Windows.

Chỉ xem xét cherry-pick nếu sau này có một commit nguồn riêng được duyệt. Khi đó kiểm `git diff-tree --name-status -r <commit>` và xác nhận commit chỉ chứa bảy path với đúng các blob trong mục 2. HEAD recovery hiện tại không mang bảy file này.

Khối dưới là lệnh **dự kiến sau phê duyệt**, gồm bước ghi patch tạm và bước áp dụng sẽ tạo file, stage đúng phạm vi đã duyệt. Chạy từng bước và kiểm kết quả trước bước kế tiếp.

```powershell
$sourceWorktree = 'D:\FIREWATCH_WEEK6_CLEAN_20261129'
$targetWorktree = 'D:\DACN_NCKH'
$reviewPaths = @(
    'scripts/week6/check_negative_cohort.py',
    'scripts/week6/prepare_model_inputs.py',
    'src/week6_cohort.py',
    'src/week6_event_metrics.py',
    'tests/test_week6_cohort.py',
    'tests/test_week6_event_metrics.py',
    'tests/test_week6_model_inputs.py'
)

if ((git -C $sourceWorktree branch --show-current) -ne 'recovery/week6-clean-20261129') { throw 'Unexpected source branch' }
if ((git -C $sourceWorktree rev-parse HEAD) -ne '0275afeb5456428fe88ea9ca71021404f7ad8a67') { throw 'Unexpected source HEAD' }
if ((git -C $targetWorktree branch --show-current) -ne 'fix-4') { throw 'Unexpected target branch' }
if ((git -C $targetWorktree rev-parse HEAD) -ne '81ba629b061edc80d3743960b33fd9386a4ff9f8') { throw 'Unexpected target HEAD' }
git -C $targetWorktree status --short --untracked-files=all
git -C $targetWorktree diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Verify the fix-4 index before applying' }

$patchPath = Join-Path ([System.IO.Path]::GetTempPath()) ('fw-fix4-seven-' + [guid]::NewGuid() + '.patch')
git -C $sourceWorktree diff --cached --binary --full-index --no-ext-diff --no-textconv --no-renames "--output=$patchPath" -- @reviewPaths
if ($LASTEXITCODE -ne 0) { throw 'Patch export failed' }
if ((Get-FileHash -LiteralPath $patchPath -Algorithm SHA256).Hash -ne 'c457071d1b722e9701a0833586012e2129fb3d5ac5feddf44af708a449d0af21') { throw 'Patch differs from approved blobs' }
git -C $targetWorktree apply --check --index -- $patchPath
if ($LASTEXITCODE -ne 0) { throw 'Patch no longer applies cleanly' }

git -C $targetWorktree apply --index -- $patchPath
if ($LASTEXITCODE -ne 0) { throw 'Patch application failed' }
git -C $targetWorktree diff --cached --name-status
git -C $targetWorktree diff --cached --check
git -C $targetWorktree status --short --untracked-files=all
```

Trước commit, xác nhận index đích đúng 7 mục `A`, chọn lọc từ working tree vẫn cho cùng blob đã review, hai file unstaged của main vẫn có diff cũ và bảy file không làm đổi GT, Gate, split hoặc protocol. Sau đó chạy regression mục 4. Lệnh commit dự kiến khi có phê duyệt commit là `git -C $targetWorktree commit --only -m 'feat(week6): add cohort preflight, event metrics, and model input checks' -- @reviewPaths`.

**Điểm dừng hiện tại:** Chờ người dùng phê duyệt thao tác chuyển. Git index, HEAD và các thay đổi sẵn có của hai worktree được giữ nguyên. Báo cáo này là tệp duy nhất được bổ sung.
