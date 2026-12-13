# Tuần 6 — Đối soát VN_NEG_43 từ Git đến Validation Gate

Audit ngày `2026-12-13` (+07:00). `VN_NEG_43` có trong danh mục và split Validation âm tính. Receipt decode v2 xác nhận `NORMAL_EOF` cho nguồn đã pin. Draft, Submit và chữ ký của lượt người dùng mô tả là **NOT VERIFIED** từ commit. Gate mới nhất đã commit nhận diện video, loại khỏi FAR và vẫn **BLOCKED**.

## Git và phạm vi bằng chứng

| Hạng mục | Bằng chứng |
| --- | --- |
| Branch và HEAD lúc audit | `week6/technical-closure-20261208` · `3b4fbb12432de1a433033a2a0d81615e593e31c0` · `2026-12-13 14:47:12 +07:00` · `docs(week6): record VN_NEG_42 review and Gate evidence`. `git ls-remote` trả cùng SHA. Diff chỉ thêm [báo cáo VN_NEG_42](vn_neg_42_review_and_validation_gate_audit.md). |
| Commit thêm ID sớm nhất tìm thấy | `84df98d8afd684425c158fb187c786b86f498792` · `2026-11-11 14:52:31 +07:00`. Diff thêm dòng danh mục và chín frame mẫu Validation. [Danh mục hiện tại](../../data/video_dataset_list.csv#L111) · [Split](../../datasets/vn_dataset/split_manifest.csv#L2922) |
| Receipt decode | `fe6e22998adb1269ec4b0be081fa1815ea94714a`. [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_43/record.json#L4) |
| Kết quả Gate mới nhất đã commit tìm thấy | Recovery V1 tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0`, tạo lúc `2026-12-12 10:26:37 +07:00` trên runtime HEAD `b20872ef840af780098cb5658d22fabf24fc4fc2`. [Gate result](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1) · [Runtime provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L298) |

Các nhánh GitHub thấy tại lúc audit gồm `main` (mặc định), `optimization/firewatch-v2`, `audit/week6-human-review-20261206`, `fix/week6-eof-auditor-closure-20261208`, `publish/week6-hardening`, `release/week6-engineering-selective`, `sync/fix4-all-files-20261207` và nhánh Tuần 6. Các nhánh chỉ thấy ở local gồm `backup/week6-before-large-file-recovery-20261129`, `fix-4`, `hardening/week6-p1-fail-closed`, `recovery/week6-clean-20261129`, `release/week6-complete-selective` và `swarm-inference-op-139c783e`.

Audit đọc commit messages, diff theo ID, artifact tại HEAD và tìm evidence reference `FULL_VIDEO_REVIEW_VN_NEG_43` trên 13 tip SHA local/ref-tracking phân biệt. Không tìm thấy commit message chứa chính xác ID hoặc artifact chứa evidence reference đó. Các test nhắc đến video dưới dạng fixture. [Expansion fixture](../../tests/test_negative_video_expansion.py#L138) · [Gate fixture](../../tests/test_validation_gate.py#L56)

## Trạng thái theo commit

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Xuất hiện trong commit | **YES** | Danh mục và frame mẫu đã được commit. Đường dẫn `datasets/negative_videos/VN_NEG_43.mp4` không có blob trong HEAD được audit. [Danh mục](../../data/video_dataset_list.csv#L111) |
| Có trong manifest/cohort | **YES** | Negative manifest có ID, chín sample thuộc `val`, category `neg`, và ID nằm trong cohort 13 video của Gate. [Negative manifest](../../data/negative_videos_manifest.json#L1439) · [Split](../../datasets/vn_dataset/split_manifest.csv#L2922) · [Gate cohort](../../scripts/validate_week6_gate.py#L55) |
| Có annotation/review record | **NOT VERIFIED** | Recovery V1 có dòng chờ review. Worksheet đã commit còn trống reviewer và timestamp. [Review queue](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L57) · [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L4) |
| Có Draft revision, đã Submit, đã ký/attested | **NOT VERIFIED** | Chưa thấy review ID, revision, `SAVE_DRAFT`, `SUBMIT_REVIEW` hoặc chữ ký cho lượt này trong phạm vi kiểm tra. Worksheet lịch sử ghi `attest_full_video_viewed=FALSE`. [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L4) |
| EOF verified | **YES** | Receipt v2 ghi `NORMAL_EOF` cho đúng SHA nguồn. [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_43/record.json#L138) |
| Gate accepted và eligible negative exposure | **NO** | Gate nhận diện row nhưng ghi `PENDING_HUMAN_REVIEW`, verdict OpenCV chưa xác minh EOF và `admissible_far=false`. Video đóng góp 0 giây. [Gate errors](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L114) · [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L164) |

## Studio và thông tin do người dùng cung cấp

Người dùng báo đã xem toàn bộ video và quan sát bụi mịn, khói từ bãi rác và nhà máy có thể gây nhầm với khói cháy. Người dùng chưa xác định được bằng chứng rõ ràng về sự kiện cháy, báo video phát bình thường và dự kiến ghi `UNCERTAIN` / `VERIFIED_NEGATIVE`. Trạng thái lưu Draft chưa có bằng chứng commit.

- **Save Draft:** SQLite giữ review UUID, video, owner, slot, status, revision, source metadata, payload và `submitted_at`. Lượt mới bắt đầu ở revision `0`. Save thành công giữ `DRAFT`, tăng revision trên cùng ID và ghi revision cùng hash payload. Payload gồm quyết định semantic, evidence, notes, hai loại interval và cờ xác nhận. [Schema](../../ground_truth_studio/review_repository.py#L59) · [Start](../../ground_truth_studio/review_repository.py#L204) · [Save](../../ground_truth_studio/review_repository.py#L228)
- **Submit / A/B / ký:** Submit yêu cầu evidence, xác nhận xem toàn bộ, kiểm tra lại SHA nguồn và xác nhận độc lập nếu là lượt A/B. Hàng `SUBMITTED` bị khóa. Export A/B cần hai lượt đã Submit của hai người khác nhau. Chữ ký theo trust policy là bước xác minh riêng. Gate chỉ đọc CSV và media. [Submit](../../ground_truth_studio/annotation_service.py#L39) · [Khóa hàng](../../ground_truth_studio/review_repository.py#L73) · [A/B](../../ground_truth_studio/independent_review.py#L44) · [Gate loader](../../scripts/validate_week6_gate.py#L1014)
- **Nhãn interval và quyết định semantic:** Chọn nhãn `UNCERTAIN` chỉ tạo dữ liệu interval khi thêm hoặc cập nhật interval. Semantic Decision được lưu riêng. Có uncertain interval thì service từ chối `VERIFIED_NEGATIVE`. [Editor](../../ground_truth_studio/app.py#L233) · [Semantic decision](../../ground_truth_studio/app.py#L270) · [Validation](../../ground_truth_studio/annotation_service.py#L27)

## Kỹ thuật, Gate và bước tiếp theo

Receipt v2 pin SHA-256 `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4`, trùng Gate và negative manifest. Receipt ghi 30 fps, 1.461 frame, 48,70 giây, timebase `1/15360`, timeline liên tục, ffprobe và FFmpeg exit `0` và `progress=end`. Metadata legacy ghi 1.464 frame và 48,8 giây. Hai digest của JSON và timeline trong receipt khớp khi tái lập biểu diễn xuống dòng CRLF từ blob Git. SHA file thực tế reviewer đã xem và nguồn gốc upstream vẫn **NOT VERIFIED**. [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_43/record.json#L110) · [Metadata legacy](../../data/video_dataset_list.csv#L111) · [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv#L66)

Gate mới nhất đã commit ghi `BLOCKED`, `phase_3_eligible=false`, Positive `0/5`, Negative `0/13` và exposure `0/5 giờ`. Blocker gồm review và attestation chưa xác minh, EOF receipt chưa gắn vào đầu vào Gate, trust root/chữ ký, signed eligible intervals, inference coverage, positive consensus và split/checkpoint lineage. Kết quả rerun tại HEAD chưa có bằng chứng. [Gate summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1) · [Negative blockers](../../scripts/validate_week6_gate.py#L1509) · [Fail-closed](../../scripts/validate_week6_gate.py#L1635)

Reviewer kiểm tra đúng video và nguồn đã pin trong Studio, rồi xác nhận Draft và revision. Nếu chưa lưu, ghi lại quan sát và kiểm tra thông báo lưu thành công cùng revision hiển thị. Nếu các hiện tượng khói vẫn khiến reviewer chưa thể xác nhận âm tính theo SOP, giữ semantic `UNCERTAIN` và mô tả bằng chứng để đối chiếu độc lập.

Audit chỉ đọc commit và ref GitHub. Không mở SQLite, đọc media local, chạy Studio, test hoặc Gate, hay thay đổi dữ liệu.
