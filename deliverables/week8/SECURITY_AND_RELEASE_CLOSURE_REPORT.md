# FireWatch Tuần 8 — Trạng thái đóng sự cố và phát hành V5

**BLOCKED.** Engineering đã xác minh theo phạm vi fixture và pytest có kiểm soát. Phát hành chưa đủ biên nhận thay khóa, retirement, quyền công bố và nghiệm thu vận hành.

| Ref đã đối chiếu trực tiếp | SHA |
|---|---|
| main | 1f4fd02bd7796ef033bec96d4684bf8c36ab3d87 |
| fix-4 | 80ccf6aee14d5441ab9b10ea2f63ed3515e2d61e |
| publish/week6-hardening | 7d6cb0ac38006d9028e0ce0fdc85c8297f766916 |
| Worktree và origin/week8/rc-7d6cb0ac | e7962431b3feb88477dc8dda66965010abd0abdc |

V5 làm việc tại D:/workspace/DACN_NCKH_week8_rc, nhánh week8/rc-7d6cb0ac. PR #4 đã merge vào main tại 1f4fd02b. Tree main trùng 7d6cb0ac và checkout CI dc8c4f14, tree 5c144d3b193dbad015c4a7b8742063513f2fd20d. Chênh main...RC là 1/1 commit, fix-4...RC là 1/26. Diff 42 tệp của RC gồm 39 tài liệu, .gitignore và hai fixture test. Mã ứng dụng, scripts, cấu hình compose không khác main. Các cập nhật V5 ở working tree, không stage.

## Quyết định theo phạm vi

| Mục | Trạng thái và căn cứ |
|---|---|
| Private key | KEY_EXPOSURE_CONFIRMED, ROTATION_PENDING, OLD_KEY_USAGE NOT_VERIFIED, HISTORY_REMEDIATION_PENDING, RELEASE_SECURITY_BLOCKED. Chứng thư công khai cũ tự ký và không SAN. [Điều tra và runbook admin](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/SECURITY_INCIDENT_CLOSURE_REPORT.md). |
| Sáu hiện vật | 6/6 có tệp local, SHA-256 bằng Git blob, đang tracked tại main và RC, không thuộc tree fix-4 hiện tại. 0 bản archive hạn chế được duyệt/xác minh. Không đề xuất lệnh untrack khả thi khi chưa có receipt. [Quyết định từng tệp](validation/PUBLICATION_DECISION_MATRIX.csv) · [Manifest lưu trữ](validation/APPROVED_STORAGE_MANIFEST.csv) · [Quy trình khôi phục](validation/DATA_RESTORATION_GUIDE.md). |
| Gitignore | 53/53 ca V4 kiểm lại thành công. 3.937 tệp đã tracked khớp ignore như V4. Gate/raw benchmark audit mới vẫn cần lưu hạn chế hoặc ngoại lệ nhỏ được duyệt, không force-add. [Audit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/GITIGNORE_AUDIT_REPORT.md). |
| Regression | Tái sử dụng biên nhận V4 vì patch của .gitignore và hai fixture khớp SHA-256 `4e45293f8c83dab1c26adf6cd42b1e61eba27957ada5f662e2641cc6b9b93e66`; package inventory không đổi và pip check exit 0. Ba log sau sửa khớp hash. Full: 741 đạt, 5 skip, 4 deselect, exit 0, loại hardware/external_service/stability. Smoke loopback V4 giữ phạm vi fixture. V5 chưa chạy lại pytest vì chỉ đổi tài liệu. Báo cáo benchmark tracked không đổi. [Regression](validation/RC_POST_FIX_RESULTS.json) · [Smoke](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/RC_SMOKE_TEST_REPORT.md). |
| Triển khai | BLOCKED/NOT_RUN cho 4 RTSP, GPU/CPU export, phone receipt và soak. [Checklist có lệnh và tiêu chí](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). |
| Khoa học | MT1 BLOCKED/PARTIAL, MT2 PARTIAL, MT3 BLOCKED, MT4 pilot không đạt, MT5 PARTIAL. Gate BLOCKED, phase_3_eligible=false, OP PROVISIONAL, FAR chính thức undefined vì exposure hợp lệ bằng 0. Giữ nguyên splits/GT, checkpoint và ngưỡng. |
| Hồ sơ | IEEEtran tiếng Anh 6 trang, giữ source/PDF đã kiểm và affiliation chờ xác nhận. Slide đã có. Demo PENDING_RECORDING. Phiếu GVHD chưa ký. |

## Tích hợp tối thiểu

23 tài liệu fix-4 cùng path với RC, 15 bản giống bytes Git và 8 bản khác. Dùng bản RC đã bổ sung evidence cho các path trùng, đối chiếu các điểm khác ở [kế hoạch tích hợp](INTEGRATION_PLAN.md). Chuyển riêng .gitignore, hai fixture và tài liệu đã duyệt lên nhánh xuất phát từ main khi được phép. Không ghép lại lịch sử fix-4/main, không sao trùng registry. [Manifest nhóm A–E](RELEASE_FILE_MANIFEST.csv) là danh sách review, chưa cấp quyền công bố.

## Duyệt cần có

Quản trị viên xác nhận lịch sử triển khai và client trust, phê duyệt thay khóa/cert và ghi biên nhận retirement. Chủ dữ liệu và bảo mật duyệt kho hạn chế, quyền cho từng tệp và bản restore đúng hash. Người phụ trách MT5 cấp staging, nguồn, runtime và điện thoại được phép. GVHD duyệt số liệu, tài liệu và nghĩa vụ còn mở. Lê Minh Thiên đối chiếu mô hình và IEEE, Mai Quốc Việt kiểm GT/quyền footage và điều phối demo. Chưa có commit, push, merge, untrack hoặc phát hành trong V5.

## Cập nhật V6 • 2026-11-30T11:54:21.590157+00:00

RC 3643d51121bc0782f580735bf5271547ca09591c, main c24d7cefcef76ac31dd13004fdc606963ee0b71f (đã đổi UI sau snapshot V5), fix-4 giữ 80ccf6ae. Thử nghiệm V6 chỉ gắn RC. Không ghép lịch sử.

**Phát hành BLOCKED.** Staging TLS xác minh, chưa chứng minh khóa production cũ đã ngừng. Copy và restore đã xác minh 6/6 trong kho NTFS chỉ user/SYSTEM, quyền công bố/untrack còn chờ. GPU RTSP mô phỏng 4.82–5.57 FPS ở luồng chậm nhất, dưới mục tiêu 15. CPU ONNX adapter 8.06–8.15 FPS ở luồng chậm nhất trong staging ngắn, vượt 5 FPS phạm vi này. Soak RUNNING tại snapshot, phone receipt chưa chạy. Gate BLOCKED, OP PROVISIONAL, FAR chính thức undefined. MT1–MT5 và ngưỡng chính thức giữ nguyên.

Tài liệu bổ sung [DOCX chỉnh sửa](FINAL_SCIENTIFIC_REPORT.docx) và [PPTX 8 slide kèm notes](DEFENSE_PRESENTATION.pptx) đã mở lại được. IEEE PDF/source giữ nguyên. Demo PENDING_RECORDING và GVHD chưa ký. [Receipt thực thi](validation/V6_STAGING_EXECUTION_RECEIPT.json).
