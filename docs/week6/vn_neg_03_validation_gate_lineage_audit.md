# Tuần 6 — Truy vết VN_NEG_03 Revision 3 đến Validation Gate

**Kết luận audit ngày `2026-12-13` (+07:00): `BLOCKED`, `phase_3_eligible=false`.** `VN_NEG_03` thuộc cohort Validation và xuất hiện trong V6. Revision 3 vẫn là `DRAFT` riêng trong Studio. Manifest được Gate đọc giữ `PENDING_HUMAN_REVIEW` và kết quả probe OpenCV. Bằng chứng EOF độc lập cho cùng byte video đã tồn tại và chưa được nối vào đầu vào Gate.

## Git và bằng chứng đã kiểm tra

| Hạng mục | Bằng chứng |
| --- | --- |
| Branch và HEAD lúc audit | `week6/technical-closure-20261208` · `789127015f457e2e52b98e64284652d866a33594`. Working tree sạch. |
| Commit sửa Studio | `070ec028d3df117430b82b1e6bd6a73777a47378` |
| Hai báo cáo trước | [Post-fix evidence](studio_post_fix_evidence_audit.md) được thêm tại `e9fc8233c10ed1ac2d25efbf3d31ad9661692928`. [Revision 3 integrity](vn_neg_03_revision_3_integrity_audit.md) được thêm tại `789127015f457e2e52b98e64284652d866a33594`. |
| Nguồn V6 | JSON ghi thời điểm `2026-12-12T01:11:32.098900Z` và HEAD runtime `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99`. Gói V6 được thêm tại `b20872ef840af780098cb5658d22fabf24fc4fc2`. Validator không có diff giữa HEAD runtime được ghi và HEAD audit. |
| Tính toàn vẹn input và output V6 | SHA-256 của cả năm input đối chiếu khớp V6: GT JSONL, split manifest, positive worksheet, negative manifest và FAR reconciliation. SHA-256 của V6 read-only report và raw Gate JSON/Markdown khớp artifact manifest. |

`provenance_gate.status=VALID` mô tả kiểm tra hiện diện và hash của input. Xác thực thẩm quyền ký, membership mà loader đọc và lineage checkpoint là các kiểm tra khoa học riêng. [V6 Git audit](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/GIT_CI_AUDIT.md) · [Artifact manifest](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/V6_ARTIFACT_MANIFEST.csv) · [V6 JSON](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/gate_audit/validation_gate_result.json) · [Provenance code](../../scripts/validate_week6_gate.py#L1557)

## Data lineage và vị trí đứt liên kết

```text
review_sessions → review_heads → audit_log → Studio export hoặc review đã ký
    DRAFT r3        head khớp     SAVE_DRAFT    chưa có artifact đủ điều kiện
                                                               ╳
negative manifest CSV → Gate CSV loader → negative_videos_gate → FAR exposure
    PENDING + OpenCV        có row          bị loại kỹ thuật       0 giây
```

| Tầng | Trạng thái của VN_NEG_03 |
| --- | --- |
| SQLite | `D:\week4_private_human_review\ground_truth_studio.sqlite3`. Review `f84b1fa1-23f5-4ea3-a6b8-f5235544dd31`, `reviewer01`, slot `annotator_01`, là head ở `DRAFT` Revision 3. Payload mang `VERIFIED_NEGATIVE`, 0 events, 0 uncertain intervals và cờ xác nhận xem toàn bộ/độc lập. SHA-256 audit `8a849b46103638c1f045aaeaf5510a641d5df5c06cb2720b01ef12504d61afe0`. |
| Audit, export và chữ ký | Có `START_DRAFT` và `SAVE_DRAFT` Revision 1–3. Không có `SUBMIT_REVIEW` hoặc action khởi tạo lượt A/B cho review này. Không thấy mục liên quan trong `exports`, thư mục export mặc định không tồn tại. Export Studio yêu cầu `SUBMITTED`. Chữ ký và artifact bên ngoài phạm vi kiểm tra là **NOT VERIFIED**. |
| CSV và loader | `runs/audits/week6/validation_negative_review_manifest.csv`, dòng 2: `PENDING_HUMAN_REVIEW`, reviewer và timestamp trống, `attest_full_video_viewed=FALSE`, `PROBED_OPENCV_OK_UNVERIFIED_EOF`. Gate đọc dòng CSV và không nhận SQLite hoặc review ID làm input. |
| GT và FAR | `data/ground_truth/events.jsonl` không có `VN_NEG_03`. `far_exposure_reconciliation.json` ghi `NORMAL_EOF` nhưng loại video vì `PENDING_HUMAN_CONTENT_REVIEW`. Gate hash file reconciliation cho provenance và tính exposure từ `negative_videos_gate.verified_exposure_sec`. |

SQLite được giữ bằng handle chỉ đọc chặn ghi đồng thời, mở với `mode=ro&immutable=1`, bật `query_only` và chỉ cho phép `SELECT`/`READ`. Exit `0`, `total_changes=0`, SHA-256 toàn file trước/sau giữ nguyên và không có WAL, SHM hoặc journal. Cấu hình private directory của tiến trình Studio đang chạy chưa được xác minh trực tiếp. [Repository](../../ground_truth_studio/review_repository.py#L228) · [Studio export](../../ground_truth_studio/export_service.py#L99) · [A/B export](../../ground_truth_studio/independent_review.py#L44) · [CSV loader](../../scripts/validate_week6_gate.py#L1046) · [Exposure calculation](../../scripts/validate_week6_gate.py#L1540)

## EOF và artifact chưa được cập nhật

- Gate yêu cầu `NORMAL_EOF` hoặc `PASS_NORMAL_EOF`, SHA media khớp và technical verdict `PASS` hợp lệ. `TRUNCATED_STREAM`, `DECODE_ERROR`, `UNKNOWN_EOF` và OpenCV probe không đủ điều kiện. V6 còn ghi lỗi tổ hợp decode status và technical verdict do verdict OpenCV bắt đầu bằng `PASS`. [Quy tắc kỹ thuật](../../scripts/validate_week6_gate.py#L1422)
- Media hiện tại có SHA-256 `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94`, khớp manifest và các hồ sơ decode. Hồ sơ Tuần 4 ghi full-stream FFmpeg exit `0`, stderr sạch, `progress=end`, 1.053 frame và hash nguồn trước/sau khớp. Recovery V1 ghi ffprobe và FFmpeg cùng exit `0`, 1.053/1.053 frame và 35,1 s. [Hồ sơ Tuần 4](../../runs/benchmarks/week4_dataset_recovery/run_20261113_v2/audit_records/VN_NEG_03.json) · [Recovery V1](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L27)
- Liên kết đã được phê duyệt từ dòng manifest tới receipt EOF cùng source SHA vẫn thiếu. Nếu áp dụng `video_audit_v2`, cần xác nhận timeline frame/packet, PTS liên tục, duration theo timebase, số đếm độc lập khớp và FFmpeg kết thúc sạch. Việc receipt lịch sử đáp ứng đầy đủ giao thức đó là **NOT VERIFIED**. [Tiêu chí v2](../../src/video_audit_v2.py#L105)
- Negative manifest còn lưu OpenCV/pending. V6 JSON/Markdown là snapshot tạo trước Revision 3. FAR reconciliation đã ghi EOF, nhưng chưa có review được chấp nhận hoặc receipt interval/coverage. Các hash input đều khớp lúc audit. [Kết quả V6](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/gate_audit/validation_gate_result.json)

## Blocker và hành động cần thiết

| Blocker | Phân loại và mức độ | Hành động |
| --- | --- | --- |
| Revision 3 là draft, manifest còn pending | `ROOT_CAUSE` · `HUMAN_ACTION_REQUIRED` · `STALE_ARTIFACT` · P0 | Trong phiên được phép ghi, chính `reviewer01` xác nhận nội dung/evidence trên đúng source SHA và Submit nếu giữ quyết định. Điều phối viên thu nhận review đã khóa theo quy trình công bố được duyệt. |
| EOF chưa được ghi nhận trong Gate | `ROOT_CAUSE` · `STALE_ARTIFACT` · P0 | Đối chiếu receipt với chính sách EOF được duyệt và gắn receipt cùng source SHA theo quy trình phê duyệt. |
| `APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED` | `CODE_OR_PROTOCOL_GAP` · P0 | Phê duyệt trust root, registry và policy, rồi tích hợp xác minh thẩm quyền, chữ ký, hiệu lực và phạm vi. |
| `SIGNED_ELIGIBLE_INTERVALS_NOT_BOUND` | `CODE_OR_PROTOCOL_GAP` · P0 | Ràng buộc ledger khoảng âm tính đã được duyệt và ký với source SHA và PTS. |
| `INFERENCE_COVERAGE_RECEIPT_NOT_BOUND` | `CODE_OR_PROTOCOL_GAP` · P0 | Ràng buộc receipt theo run, checkpoint/config, source và frame/PTS coverage cho cả baseline và temporal. |
| `PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED` | `CODE_OR_PROTOCOL_GAP` · `NOT_VERIFIED` · P0 | Chứng minh membership mà loader thực sự đọc và lineage checkpoint. V6 ghi 2.547 nhóm byte trùng D-Fire Train/Val và chưa xác minh commit hoặc digest dữ liệu training lịch sử. |
| Positive independent review pending | `HUMAN_ACTION_REQUIRED` · P0 | Annotator 2 hoàn thành 5 review độc lập. Điều phối viên đối chiếu nhãn, timing và bất đồng theo SOP, rồi thu nhận attestation có chữ ký. |
| Negative verified `0/13`, exposure `0/5 h` | `DOWNSTREAM_EFFECT` · P0 | Gỡ các blocker trên và xử lý thiếu exposure qua cohort được phê duyệt. Tổng thời lượng khai báo của 13 video chỉ 1,4805 giờ trước khi loại đoạn không đủ điều kiện. |

[Gate fail-closed](../../scripts/validate_week6_gate.py#L1482) · [Trust policy](../../reports/audits/week6/TRUST_POLICY_V1_DESIGN.md#L81) · [V6 scientific audit](../../reports/audits/week6/week6_closure_v6_20261212T010847Z/GATE_READ_ONLY_V6.md)

## Rerun và trạng thái cuối

Gate CLI tạo thư mục rồi ghi JSON/Markdown. Mặc định output nằm trong repo. Chỉ định thư mục ngoài repo vẫn tạo output. Script chuẩn bị manifest cũng ghi CSV và Markdown. Audit không chạy các entry point này, không chạy Studio hoặc decode, không thay đổi review, GT, manifest, verdict hay dữ liệu. Lệnh đọc kết quả V6 đã lưu:

```powershell
git show HEAD:reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/gate_audit/validation_gate_result.json
```

**Trạng thái theo bằng chứng hiện có:** `BLOCKED`, `phase_3_eligible=false`, Positive `0/5`, Negative `0/13`, exposure `0/5 h`, FAR chưa xác định. **NOT VERIFIED:** cấu hình tiến trình Studio đang chạy, artifact ký bên ngoài phạm vi kiểm tra, receipt EOF được Gate chính thức chấp nhận và kết quả rerun mới. [Ghi output](../../scripts/validate_week6_gate.py#L1674) · [CLI defaults](../../scripts/validate_week6_gate.py#L1822) · [Chuẩn bị manifest](../../scripts/prepare_week6_validation_negative_review.py#L306)
