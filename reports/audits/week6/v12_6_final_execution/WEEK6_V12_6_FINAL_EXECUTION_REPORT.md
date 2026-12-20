# FireWatch Week 6 V12.6

Nhánh `week6/technical-closure-20261208`, HEAD `6712714cc8b5078e17577a858578ac6be965ee32`. Source và hồ sơ V12.6 là LOCAL_UNCOMMITTED.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Native detector capture | PASS | Real FFmpeg/ByteTrack and synthetic YOLO checkpoint; official NOT_RUN |
| Independent Test | PASS | Signed synthetic Test scope; independent permit and prelocked Validation OP |
| 48 outside-cohort negatives | PARTIAL | 15 excluded by exact Train/Test identity; 33 pending owner provenance, 0 released |
| Five HOLD sources | PARTIAL | Four technical dossiers ready; VN_NEG_48 requires clean source; no HOLD removed |
| M0 | BLOCKED | 22 submissions preserved; Test audit-only; production PTS pins and signed approvals pending |
| Strategy C lineage | PARTIAL | Historical run receipt, checkpoint, config and replay linked; source commit and permit unverified |
| B2 | PARTIAL | Train/Val fixture and permit guard; no qualifying checkpoint or production training |
| D-Fire | PARTIAL | 752 rows in 257 groups; scope and source rights pending |
| Studio | PARTIAL | Existing listener opened; no data changes from this task; signer handoff ready |
| Scientific Gate | BLOCKED | New scope or valid production permit unavailable; exposure accepted 0 |
| Official experiments | NOT_RUN | Scientific Gate and production permits unavailable |
| TARGETED | FAIL | 3 failed, 58 passed in 29.32s |
| TARGETED_FINAL | PASS | 95 passed in 82.11s (0:01:22) |
| TARGETED_SNAPSHOT | PASS | 95 passed in 90.06s (0:01:30) |
| FULL | PASS | 1338 passed, 15 skipped, 1 warning, 83 subtests passed in 393.45s (0:06:33) |
| FULL_SNAPSHOT | PASS | 1338 passed, 15 skipped, 1 warning, 83 subtests passed in 375.16s (0:06:15) |
| BROWSER | FAIL | 1 failed, 9 passed, 26 deselected in 337.87s (0:05:37) |
| BROWSER_FOCUSED | PASS | 1 passed in 34.01s |
| BROWSER_FINAL | PASS | 10 passed, 26 deselected in 352.96s (0:05:52) |

48 nguồn ngoài cohort có 13997.549317 giây đã đạt kỹ thuật từ V12.5. 15 nguồn khớp SHA đã dùng ở Train/Test (7920.167867 giây). 33 nguồn còn chờ bằng chứng nguồn vật lý, split và quyền (6077.381450 giây). Gate tính 0/18.000 giây. Bảng eligibility có lý do theo từng video. Đối chiếu exact SHA, catalog alias và manifest không loại trừ bản quay lại hoặc bản đã transcode.

Profile NVDEC giới hạn 300 frame ở ba vị trí của VN_NEG_47 chỉ dùng để phân tích thông lượng. Receipt software full decode V12.5 vẫn là bằng chứng EOF toàn video. VN_NEG_48 chờ nguồn sạch.

Lỗi Edge đã quan sát thấy span bọc radio bị lớp giao diện chặn click. Harness chuyển sang label của đúng radio trong sidebar, xác nhận trạng thái đã chọn và đợi Streamlit kết thúc rerun. Các assertion nghiệp vụ về preview, xác nhận lô, draft và cách ly reviewer giữ nguyên. Log các lượt lỗi vẫn được lưu.

Dùng RUNBOOK.md để vận hành capture, OP lock và Test độc lập sau khi có scope và permit thật. Dùng HUMAN_ACTIONS_REMAINING_ONLY.md để bắt đầu từ POS_08 amendment và phân công đúng role.
