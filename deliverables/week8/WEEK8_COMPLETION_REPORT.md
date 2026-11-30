# Hoàn thiện Tuần 8 — Master Prompt V3

**PARTIAL**, run `W8V3-20261130-7d6cb0ac`. Checkout `fix-4@0275afeb5456428fe88ea9ca71021404f7ad8a67`. Candidate thực tế `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` chứa lịch sử cả main và fix-4. Dùng lại báo cáo, registry, card, slide, giấy nghiệm thu, hai bản đọc cũ và readiness. Không thực hiện lại broad audit.

- [Kiểm kê và ma trận bàn giao](validation/WEEK8_DELIVERABLE_GAP_REPORT.md), [manifest commit đề xuất](RELEASE_FILE_MANIFEST.csv).
- [Bản thảo IEEEtran tiếng Anh 6 trang](IEEE_MANUSCRIPT.pdf), [nguồn](IEEE_MANUSCRIPT.tex) và [kiểm tra định dạng](validation/IEEE_COMPLIANCE_REPORT.md).
- [Review hợp nhất](validation/INTEGRATION_CANDIDATE_REPORT.md) và [receipt test](validation/REGRESSION_RESULTS.json).
- [Đăng ký bằng chứng](EVIDENCE_REGISTRY.md) và [báo cáo khoa học](FINAL_SCIENTIFIC_REPORT.md).

Gate BLOCKED, OP PROVISIONAL, Phase 3 bị chặn. Bằng chứng lịch sử MT4 seed 42 và MT5 file local giữ nguyên phạm vi. Lượt V3 chưa xác nhận video 3–5 phút hoặc chữ ký. Candidate có media, DB và log cần phân loại trước phát hành.

Đã parse AST 47 blob Python đổi tại SHA ứng viên, render 8 slide và biên dịch IEEEtran 6 trang. [CI ứng viên](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/46396331397) kết thúc success. Log discovery ghi 390 tests, 387 đạt, 3 skip. Bước audit riêng ghi 66 đạt, không cộng hai tập vì có thể trùng. Regression pytest local còn NOT_RUN. Trạng thái, SHA, lệnh, thời gian và phạm vi ghi trong JSON.

**Phân công.** Lê Minh Thiên đối chiếu số liệu detector/MT4 và nguồn raw, xác nhận affiliation, đọc bản IEEE và duyệt quyền checkpoint. Mai Quốc Việt xác nhận GT/timeline và quyền video, thực hiện candidate regression trên môi trường đã duyệt, diễn tập và ghi video/receipt điện thoại khi được cấp nguồn. ThS. Nguyễn Hữu Trung xác nhận phạm vi nghiệm thu và quyền phát hành.

**Việc kỹ thuật tiếp theo.** Tạo worktree đúng SHA và chạy targeted tests sau phê duyệt, ưu tiên stop/reconnect, tracker isolation, matching, fail-closed gate, thay đổi vị trí và SQLite. Đưa ca API/Telegram vào pha mock khi dependency tương thích. Sau đó staging riêng nếu được cấp quyền.

Commit đề xuất: `docs(week8): finalize research deliverables and acceptance evidence`. Chỉ chọn các dòng PROPOSE_REVIEW trong manifest sau review, cân nhắc đưa manifest kèm theo. Không đưa model, dữ liệu private, graph cache, database, log thô, media chưa có quyền hoặc PDF nội bộ cũ vào commit công bố.

## Cập nhật V4

[Hồ sơ ứng viên](RELEASE_CANDIDATE_REPORT.md) ghi provenance CI tree trùng ứng viên, pytest targeted 210 đạt, suite gốc 740 đạt / 1 lỗi fixture và suite sau sửa 741 đạt / 5 skip / 4 deselect. Smoke fixture exit 0. Audit xác nhận private key trong lịch sử công khai và phạm vi công bố còn chặn.

## V5

[Đóng sự cố và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md) cập nhật refs, bản archive chờ duyệt và các mục MT5. Vẫn giữ bản IEEE đã kiểm, demo chờ quay và chữ ký chờ duyệt.

## V6

Xem [trạng thái đóng và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md). Đã chạy staging TLS, RTSP mô phỏng, ONNX parity, benchmark CUDA/CPU và Telegram mock. Đã xuất DOCX/PPTX. Soak chưa có kết quả cuối tại snapshot. Chưa có receipt trên điện thoại. Không chạy Phase 3. Không chạy lại regression V4 để thay số lịch sử.
