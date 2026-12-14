# FireWatch Tuần 6 — Kiểm toán Gate Validator P1 và CI #117

Snapshot kiểm toán `f640f14f59008af7a1e5aeebe62465446169f43a` trên `week6/technical-closure-20261208`. Parent `57757effd164963998273976d7d035c03941fa73`, main `469992308dae646d37ae2036fb9741ec5338d02e`, merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Nhánh Tuần 6 ahead 79 và behind 20 tại snapshot. Commit được audit chỉ thêm [báo cáo decode và CI #116](p0_decode_status_consistency_ci116_audit.md). Chưa có bản sửa P1 tại snapshot này. Cuộc audit chỉ đọc Git và metadata GitHub, không chạy project code hoặc test.

**Scientific Gate `BLOCKED`, `phase_3_eligible=false`.** Recovery V1 ghi 0/5 positive events, 0/13 negative videos, 0/18.000 giây exposure đủ điều kiện và FAR `UNDEFINED`. Runner ablation vẫn yêu cầu trusted permit. [Gate receipt](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) · [Phase 3 guard](../../scripts/run_week6_ablation.py#L47)

## CI #117

Workflow `CI - Test Suite & Video Audit Integrity`, run `49343813832`, sự kiện `push`, attempt 1, head SHA `f640f14f59008af7a1e5aeebe62465446169f43a`. Job duy nhất `test` ID `151846037538` và workflow đều `completed / success`. Run bắt đầu 00:08:21 và cập nhật cuối 00:13:52 ngày 15/12/2026 UTC+07. [Run #117](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49343813832) · [Job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49343813832/job/151846037538)

| Bước | Kết quả metadata GitHub |
| --- | --- |
| Set up job, checkout, Python 3.10, FFmpeg và dependencies | `completed / success` |
| Video Audit & Poisson | `completed / success` |
| Temporal Verifier & Event Eval | `completed / success` |
| Pytest Scheduler, Detector, ONNX, Camera và API | `completed / success` |
| Week 6 EOF, Parity và Guard | `completed / success` |
| Post Python, Post Checkout và Complete job | `completed / success` |

Endpoint log chi tiết trả HTTP 403, vì vậy test counts, warning và exit code từng lệnh là `LOGS_UNAVAILABLE`. CI này áp dụng cho commit báo cáo decode, còn Scientific Gate vẫn blocked.

## Phát hiện và đề xuất sửa

| ID · Severity | Bằng chứng và ảnh hưởng | Sửa dự kiến và điều kiện nghiệm thu |
| --- | --- | --- |
| G1 · P1 | Gate dùng `startswith("PASS")` ở mức technical predicate. `NORMAL_EOF` ghép với `PASS_OPENCV_PROBE_UNVERIFIED_EOF` có thể qua kiểm kỹ thuật nếu SHA khớp. Predicate có từ `5ba7f4b5e79814c69f6c2e9869accde0d69dafb2`, status allowlist từ `e44d85e46a36de2374e3b872f5c54e8142ded856`. | Dùng allowlist cặp cụ thể theo producer. Với strict producer dùng cặp `NORMAL_EOF` + `PASS` và receipt strict cùng SHA. Chỉ xử lý các alias lịch sử qua adapter có version. Test cặp probe đúng, cặp mâu thuẫn, EOF hợp lệ, thiếu receipt và raw status lạ. [Validator](../../scripts/validate_week6_gate.py#L1422) |
| G2 · P1 | Producer legacy ở `5b605d1f5cbef1bcd13e75d0e1cd5ffebce0ca57` có thể nhận nonfatal exit 0 và probe thành công là EOF. Gate chưa bind EOF token với chứng cứ strict decoder và timeline. | Yêu cầu SHA, source ID, command, decoder diagnostics, frame count và native PTS từ cùng receipt. Test nonfatal exit 0 có lỗi NAL, truncation và count khớp nhưng timeline thiếu. [Legacy producer](../../scripts/prepare_week6_validation_negative_review.py#L124) · [Strict auditor](../../scripts/audit_negative_video_technical_integrity.py#L1056) |
| G3 · P1 | Gate băm năm file input và ghi HEAD. Chưa xác thực các hash qua receipt được ký và gắn đúng artifact role, run, split và checkpoint. | Ràng buộc receipt với role, source commit, dataset/split, checkpoint, config và signer. Test sai role, sai run, sai commit, SHA rỗng/sai định dạng/sai bytes và cùng SHA dưới hai identity. [Provenance audit](../../scripts/validate_week6_gate.py#L1557) |
| G4 · P0 | Summary legacy cộng duration khai báo sau kiểm một reviewer và trạng thái của row, rồi có thể xuất `gate_verdict=PASSED` và `phase_3_eligible=true`. Flag có từ `39d3ac678dafde7289258babd02430b97fecc7ba`. Quy tắc cộng duration có từ `007f0494c06c871b1cc7d64fe06a196553c9f515`. Test hiện hành kỳ vọng `true` cho năm record dùng SHA dạng `hash_0` và một reviewer. | Chuyển summary thành số liệu chẩn đoán, giữ flag false; nếu giữ field để tương thích, ghi scope legacy rõ ràng. Đổi kỳ vọng test và thêm trường hợp thiếu chữ ký A/B, interval, PTS coverage, trùng khoảng, PENDING/HOLD, exposure 0 và thiếu permit. [Summary](../../src/negative_video_ingestion.py#L614) · [JSON export](../../src/negative_video_ingestion.py#L743) · [Test legacy](../../tests/test_negative_video_ingestion_pipeline.py#L398) |
| G5 · P1 | Builder từ `8fc5829e6318531482175616f3cc488654838bdb` bỏ qua so SHA khi field thiếu/rỗng, có thể để lọt ID vắng ở cả hai snapshot, chọn session đầu theo slot và tạo thư mục đích sớm. | Bắt buộc source SHA và authoritative review head, kiểm đủ 17 video ID, staging và publish sau khi xác nhận manifest/checksum. Test ID thiếu, head sai, SHA rỗng, lỗi giữa run và output đã tồn tại. [Builder](../../scripts/week6/build_human_review_package.py#L361) |
| G6 · P2 | Renderer có từ `3701d2e03b899778fe8ed5fa2f7d4f84527b4187` gộp technical failure count với ghi chú hard-code về VN_NEG_48. | Tách 12 probe thiếu EOF proof khỏi một ca decode error trong receipt lịch sử. Kiểm format bằng fixture 12+1. Giữ nguyên 2 HOLD, verdict gốc và exposure 0. [Renderer](../../scripts/validate_week6_gate.py#L1745) |

## Gate, human review và exposure

- Gate CSV hiện chặn thiếu cột SHA, SHA rỗng/sai độ dài/non-hex, byte mismatch và SHA trùng giữa video ID. Kiểm byte cần đi cùng source authority, split và receipt lineage. [SHA validation](../../scripts/validate_week6_gate.py#L1340)
- Studio kiểm hai submission đã khóa, hai `person_id` khác nhau, attestations, source SHA và event boundaries. Cần signer registry và trust chain để công nhận review. HOLD và PENDING tiếp tục bằng 0 giây exposure. [Independent review](../../ground_truth_studio/independent_review.py#L45) · [Adjudication](../../ground_truth_studio/adjudication_service.py#L26)
- Gate chính gắn điều kiện signed intervals và paired inference coverage. 5.046,887 giây technical candidate chưa được cộng. Khi có evidence đã duyệt, lấy hợp các khoảng PTS hợp lệ để tránh cộng trùng. FAR với denominator 0 là `UNDEFINED`. [Exposure summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/NEGATIVE_EXPOSURE_SUMMARY.json) · [FAR metric](../../src/week6_event_metrics.py#L110)
- Recovery V1 dùng Gate source `b20872ef840af780098cb5658d22fabf24fc4fc2`, archive `ee5bcd3f275a07209e9f565219e55e4482a70cd0`, receipt SHA-256 `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de`. Ba payload `validation_gt_review_worksheet.csv`, `validation_negative_review_manifest.csv` và `far_exposure_reconciliation.json` vẫn `NOT_IN_GIT` ở path được pin. [Receipt Recovery V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)
- Gate chính luôn thêm blocker cho trust, physical split/checkpoint lineage và signed positive attestations. Inventory auditor xuất false và builder yêu cầu Gate blocked/false. Summary legacy là producer riêng có thể xuất true. Runner ablation vẫn chặn khi thiếu trusted permit. Chưa có bằng chứng Phase 3 đã chạy. [Gate tổng](../../scripts/validate_week6_gate.py#L1635) · [Runner](../../scripts/run_week6_ablation.py#L97)

## Phạm vi test và nghiệm thu

Gate tests đã bao phủ thiếu SHA, định dạng sai, hash mismatch, probe-only, unknown EOF, truncation, decode error và zero exposure. Guard tests chặn approval flag đơn lẻ hoặc receipt pass thiếu permit. Các test còn cần là cặp status/verdict trái nghĩa, source-bound strict EOF, signature thiếu hoặc sai, hai account cùng principal, HOLD xuyên suốt và coverage interval thiếu hoặc trùng. Test mang tên missing reviewer signature hiện xóa reviewer name; test đó chưa kiểm chữ ký mật mã. [Gate tests](../../tests/test_validation_gate.py#L1141) · [Fail-closed tests](../../tests/test_week6_gate_fail_closed.py#L104) · [Phase 3 guard tests](../../tests/test_week6_ablation_execution_guard.py#L22)

| Mốc | Trạng thái | Khoảng thiếu |
| --- | --- | --- |
| MT1 | `BLOCKED` | Thiếu nghiệm thu 20 positive, 5 giờ negative exposure, 1.000 frame VN và cross-review 10% theo cùng corpus đã duyệt. |
| MT2 | `PARTIAL` | Hai họ detector có receipt vượt mAP50 0,75 trong phạm vi đã đo. Thiếu 4 họ đầy đủ, seed, B2 và loader lineage. |
| MT3 | `BLOCKED / NOT_RUN` | FAR undefined, Gate chưa mở và OP/paired coverage chưa đủ cho kiểm định. |
| MT4 | `PARTIAL` | Pilot replay +1,58 pp VN và −3,05 pp D-Fire hụt ngưỡng +5/−2 pp. Thiếu multi-seed và Independent Test. |
| MT5 | `PARTIAL` | Có loopback, replay và soak lịch sử. Thiếu physical camera, device receipt và soak cùng phiên bản nghiệm thu. |

Chủ dự án cần xác nhận nguồn/quyền/privacy, giải quyết timeline POS_07/POS_08 và mapping POS_17/POS_18, giữ HOLD VN_NEG_44/45 tới khi giải quyết, rồi chốt disposition VN_NEG_48. Reviewer A/B thực hiện review độc lập và ký trên đúng SHA. Nhóm nghiên cứu duyệt protocol, trust root, nguồn bổ sung và signer. MT5 cần người quản lý cung cấp camera thật và điện thoại nhận ảnh. [Gói giao việc V3](p0_human_review_assignment_v3.md)

Tuần 6 chưa đủ điều kiện đóng. Ưu tiên sửa summary legacy và status/verdict dưới phạm vi được cấp quyền. Các bản sửa và test ở đây là đề xuất; báo cáo này ghi nhận kết quả audit và CI #117.
