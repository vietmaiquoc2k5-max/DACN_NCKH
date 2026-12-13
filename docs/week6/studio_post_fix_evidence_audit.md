# Tuần 6 — Bằng chứng sau bản sửa Ground Truth Studio

Ngày đối chiếu `2026-12-13` (+07:00). Báo cáo này lưu bằng chứng cho bản sửa `KeyError: editing_payload` và lần chạy lại test do người dùng cung cấp. Báo cáo điều tra ban đầu nằm tại [Studio session state audit](studio_session_state_audit.md).

## Git baseline

| Mục | Bằng chứng |
| --- | --- |
| Nhánh | `week6/technical-closure-20261208` |
| Commit trước bản sửa | `503b1efc328d1630abc2e4edbe6e755d4e78ad9b` |
| Commit bản sửa và regression tests | `070ec028d3df117430b82b1e6bd6a73777a47378` · `fix(week6): restore missing Studio review payload` |
| HEAD tại thời điểm audit | `070ec028d3df117430b82b1e6bd6a73777a47378` |
| Remote tại thời điểm audit | `git ls-remote --exit-code origin refs/heads/week6/technical-closure-20261208` trả exit `0` và cùng SHA. |
| Phạm vi từ baseline | Một commit, hai file: `ground_truth_studio/app.py` và `tests/test_gt_studio_ui.py`. Working tree sạch trước khi lưu báo cáo này. |

## Kết quả đối chiếu

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Guard `editing_payload` | **VERIFIED** | Nạp lại từ row đã qua kiểm tra owner khi ID đổi hoặc khóa thiếu. Resume cùng ID giữ payload chưa lưu. ID thiếu hoặc sai owner dừng trước editor. [Source](../../ground_truth_studio/app.py#L128) · [Guard](../../ground_truth_studio/app.py#L186) · [Owner check](../../ground_truth_studio/review_repository.py#L196) |
| Revision 3 trên fixture | **VERIFIED** | SQLite bật `query_only`. Sau mở và resume, payload, revision, SHA-256, head và số hàng audit giữ nguyên. [Snapshot](../../tests/test_gt_studio_ui.py#L31) · [Test](../../tests/test_gt_studio_ui.py#L133) |
| Revision 3 thật của `VN_NEG_03` | **NOT VERIFIED** | Chưa xác định private directory của instance, review ID, owner hoặc hash trước sửa. Audit không mở UI hay SQLite thật. |
| Positive, Negative và VN_POS Candidate | **PASS trên fixture** | Test UI qua Positive và Negative, gồm đổi review ID. Test Candidate mở editor và kiểm tra draft. [UI](../../tests/test_gt_studio_ui.py#L96) · [Candidate](../../tests/test_preannotation_studio.py#L71) |
| A/B và blind re-review | **PARTIAL** | A/B và blind re-review pass ở lớp repository/service. Hai nút UI tương ứng được đọc từ source, chưa được bấm trực tiếp trong các test đã chạy. [Source UI](../../ground_truth_studio/app.py#L148) · [A/B tests](../../tests/test_gt_studio_independent_rounds.py#L8) · [Blind re-review test](../../tests/test_gt_studio_recovery.py#L91) |
| GitHub Actions | **VERIFIED** cho kết luận, **PARTIAL** cho log | Workflow `CI - Test Suite & Video Audit Integrity`, run `49077763899`, job `150965614186` trên đúng SHA `070ec028d3df117430b82b1e6bd6a73777a47378`. Run, job và bốn bước test báo `success`. API tải log trả HTTP 403. Check-run không cung cấp test summary, nên chưa có số test CI hoặc log từng ca. [Run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49077763899) · [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49077763899/job/150965614186) |

## Lệnh kiểm thử

```powershell
.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=long tests/test_gt_studio_ui.py tests/test_gt_studio_independent_rounds.py
.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=long tests/test_preannotation_studio.py::TestPreannotationStudio::test_candidate_ui_shows_only_provisional_split_and_blank_draft tests/test_gt_studio_recovery.py::TestStudioRecovery::test_one_account_submit_resume_export_and_blind_round
```

| Bằng chứng | Suite Studio UI và Independent A/B | Candidate UI và blind re-review |
| --- | --- | --- |
| Codex chạy trực tiếp trên HEAD `070ec028…` | Exit `0`, `11 passed in 36.70s` | Exit `0`, `2 passed in 11.23s` |
| Log PowerShell do người dùng cung cấp khi chạy lại | `11 passed in 35.60s` | `2 passed in 10.75s` |

Log do người dùng cung cấp có summary pytest cho cả hai lệnh. Đoạn log không ghi SHA hay giá trị `$LASTEXITCODE`, nên hai giá trị đó chỉ được xác nhận trực tiếp cho lượt chạy Codex.

Môi trường lượt Codex là Windows x64, Python `3.10.11`, pytest `9.2.0`, Streamlit `1.65.0`, OpenCV `5.0.0.93`, NumPy `2.2.6`, SQLite `3.40.1`, FFprobe `9.1`. Streamlit `1.65.0` thấp hơn mức `>=1.66` trong requirements riêng của Studio. [Studio requirements](../../ground_truth_studio/requirements.txt#L2)

Test dùng media và config tổng hợp trong thư mục tạm ngoài working tree. SQLite nằm dưới `private/ground_truth_studio.sqlite3` hoặc `solo_private/ground_truth_studio.sqlite3` của từng fixture. Teardown dọn thư mục tạm. `--noconftest` tránh cấu hình pytest gốc chuyển file tạm vào repo. Không có thao tác lên Ground Truth, reviewer signoff hay Revision 3 thật. [Fixture](../../tests/gt_studio_fixtures.py#L22) · [Cấu hình pytest gốc](../../conftest.py#L1)
