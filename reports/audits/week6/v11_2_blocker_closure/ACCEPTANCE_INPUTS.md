# Đầu vào cần để tháo khóa khoa học

| Gói nhận thực tế | Bắt buộc gắn với | Thẩm quyền |
| --- | --- | --- |
| Canonical video | Video/event ID, SHA-256, frame ordinal và thời gian native PTS, timebase, resolution, EOF strict | Chủ dự án và nguồn được duyệt |
| Review độc lập | Hai người thực sự độc lập, signed attestation blind, payload SHA, review ID/revision, provenance | Hai reviewer và điều phối viên |
| Consensus/phân xử | Cả hai review head gốc, quyết định có chứng cứ, interval chính xác và artifact hash | Adjudicator có thẩm quyền |
| Exposure | Cohort held-out, source rights và privacy, dedupe nguồn vật lý, interval đã ký và audited coverage | Chủ dự án và reviewer |
| Checkpoint lineage | M0/Strategy C SHA-256, split và config hash, run ID, seed, code, freeze, replay membership và loader receipt | Người giữ hồ sơ run |
| Production trust/verifier | Public key đã phê duyệt theo role, key ID, signature policy, revocation và kiểm chữ ký trên đúng manifest | Quản trị trust và chủ dự án |
| Training/Phase 3 permit | Bind source/checkpoint/dataset/config/protocol và scope phép thử; tiếp tục fail-closed khi thiếu bằng chứng | Người cấp permit thực |

V11.1 pin M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` và Strategy C `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df`. Replay 463 / 2.312 lượt trình bày là kỹ thuật pilot 20,026%, chưa gắn checkpoint với split huấn luyện được phê duyệt. B2 chưa đủ lineage. Hồ sơ kỹ thuật EOF mới có thể cải thiện chẩn đoán nguồn. Chỉ chạy lại Gate khi có gói bằng chứng khoa học hợp lệ mới.

Khi đủ điều kiện, khóa quy tắc chọn Operating Point trên Validation trước Test. Tái dùng `configs/experiments/week6_protocol.yaml` cho image size, confidence, k/N và ngày/đêm. So sánh trên cùng video, checkpoint, PTS và exposure hợp lệ. Bảng FAR, Event Recall, Event F1, Delay và biểu đồ FAR–Delay chỉ lấy từ kết quả chạy chính thức. Khi exposure bằng 0, FAR không xác định.

