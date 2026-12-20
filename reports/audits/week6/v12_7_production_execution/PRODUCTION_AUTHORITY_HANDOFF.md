# Bàn giao thẩm quyền FireWatch V12.7

## Bước hiện tại trong Studio

Mở http://127.0.0.1:8514 bằng tài khoản `annotator_02`. Vào **Đề nghị chỉnh lý POS_08**, ghi lý do đối chiếu hai bản FIRE và SMOKE đã khóa, rồi bấm **Gửi yêu cầu**. Studio cần báo **Đã lưu yêu cầu** và ghi `POS08_AMENDMENT_REQUESTED` cho bản SMOKE hiện hành. Kiểm tra receipt bằng `HUMAN_PROGRESS_RECEIPT.json`. Nếu đã có receipt đúng hai revision, dừng ở bước đó và không gửi lại.

Sau amendment, điều phối dùng `CANONICAL_AVI_DOSSIER.json` để trình chủ dự án xác minh quyền đối với đúng AVI POS_07/08/17/18 và gắn receipt vào SHA nguồn và native timeline. Điều phối giao lại đúng bốn draft của reviewer A. Reviewer B tiếp tục VN_NEG_46 từ **Negative Review** → **BẢN NHÁP CỦA TÔI**. Chỉ chia sẻ bảng điều phối với người được phân quyền. Mỗi reviewer tiếp tục thấy phạm vi blind của chính mình.

## Nguồn âm tính và quyền sử dụng

- **Điều phối / kỹ thuật**. Mở `TECHNICAL_APPROVAL_QUEUE.csv` và kiểm tra đúng SHA, timeline, packet/frame và hash receipt cho VN_NEG_44/45/47/49. Ghi quyết định kỹ thuật có thẩm quyền theo protocol hiện hành. Với VN_NEG_47, hồ sơ phần mềm đủ packet/frame/PTS/EOF và phép đo NVDEC giới hạn thuộc bằng chứng chẩn đoán. Nếu protocol chấp nhận decoder phần mềm, dùng chính receipt phần mềm. Giữ trạng thái HOLD đến khi quyết định được ghi nhận. Sau đó đi theo hàng đợi nội dung và kiểm tra submission đã có trước khi phân công.
- **Người quản lý nguồn của VN_NEG_48**. Cung cấp đúng file master sạch của bản ghi VN_NEG_48 cùng ID sự kiện thu, quyền và mốc timeline nguồn. Không ghi đè file hỏng hiện tại hay dùng bản đã transcode để chứng minh timeline của file cũ.
- **Chủ dự án**. Trong `COHORT_33_OWNER_REVIEW.csv`, đặc biệt kiểm tra source group vật lý, giải thích cột tham chiếu Train/Test và receipt quyền hoặc giới hạn quyền riêng tư. Có thể xác nhận theo nhóm khi một receipt chứng minh được toàn bộ video và hash thuộc nhóm. Hai nguồn khác SHA vẫn có thể là các đoạn cắt cùng bản ghi. Giữ 15 trường hợp khớp SHA Train/Test trong `COHORT_15_EXACT_EXCLUSIONS.csv` ngoài đề xuất Validation. Chỉ trình nội dung duyệt khi provenance đã xác minh.
- **Chủ dự án / chủ dữ liệu D-Fire**. `DFIRE_GROUP_RIGHTS_DOSSIER.csv` có 257 group ID, hash thành viên và strict manifest pin. Quyết định theo nhóm. Giữ nguyên 752 dòng liên kết, quarantine 653 nhóm và Test27 PA1.

## Trust root và signed PTS

Quản trị viên giữ trust root production ngoài repository, ghi từng public key cùng actor thực tế, key ID, role và thời hạn. Dùng role `project_owner`, `reviewer_a`, `reviewer_b`, `adjudicator`, `pts_approver` hoặc `permit_issuer` theo đúng nghiệp vụ. Mỗi reviewer giữ khóa và danh tính riêng. Chuyển SHA-256 của trust root và scientific scope qua kênh riêng đã xác minh. Đổi key hoặc revoke cần cập nhật pin qua cùng kênh.

`PTS_UNSIGNED_PAYLOAD.json` do CLI hiện hành tạo từ đúng ledger và 38 native mapping đã đối chiếu. Người giữ role `pts_approver` kiểm tra danh sách trước khi ký. Nếu chỉ duyệt một phần, tạo payload mới bằng `prepare-pts-approval` với đúng danh sách `--case` được duyệt. Admin kiểm tra receipt trước khi import:

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py verify-pts-approval --trust-root $Root --root-sha256 $RootPin --receipt $SignedPtsReceipt --ledger $Ledger --case $CaseId --output $OperatorLocalOutput
```

`verify-pts-approval` dùng ledger và chính danh sách case trong receipt để xác minh. Các cờ `--case` và `--output` là tham số bắt buộc của CLI chung. Receipt đã xác minh vẫn cần Admin nhập qua **Điều phối PTS M0** → **Receipt PTS đã ký** → **Xác minh và nhập receipt PTS**. Kiểm tra audit by case trước khi phân công. Giữ 19 ca Test ở chế độ audit-only.

Admin truyền `GT_M0_PTS_POLICY` và `GT_M0_PTS_POLICY_SHA256` vào **chính tiến trình** khởi động Studio. Policy ghim đường dẫn và SHA-256 của ledger và trust root. Các biến của shell hiện tại không xác nhận các biến của Studio đã chạy. Khi cần nạp policy mới, phối hợp reviewer lưu phiên và xin phép restart trước. Không chuyển private key hoặc nội dung xác thực qua chat, Git hoặc ZIP.

## Permit và thực nghiệm

- **Reviewer / adjudicator**. Tạo và ký review receipt theo đúng own export, role, video, SHA, native PTS, attestation, revision và scope. Trình phân xử sau kiểm tra độc lập trên VN_NEG_42/43/50/52/53. Với VN_NEG_03/51, 102,58 giây có hai claim âm tính khớp head và source qua đọc kho. Cần chứng minh độc lập và signed scope trước khi Gate tính exposure.
- **Chủ dự án**. Ký authoritative Validation scope độc lập với submitted bundle. Ghim canonical sources, timeline, exact cohort, event IDs, manifest, config và checkpoints. Dùng `prepare-operator` để xác minh scope và tạo operator config.
- **Người cấp quyền huấn luyện**. B2 dùng `FIREWATCH_TRAINING_PERMIT` và `FIREWATCH_TRAINING_PERMIT_SHA256` trỏ tới hồ sơ production được người có thẩm quyền phê duyệt, operation `baseline_b2_mobilenetv3`, đúng input hash, tham số, output mới, hạn và dataset fingerprint. Đây là permit do operator ghim qua kênh độc lập theo `src/training_guard.py`. Giữ nguyên manifest Train/Val và file initial weights đã kiểm tra. Không dùng permit hồi tố cho M0 hoặc Strategy C.
- **Người cấp quyền đánh giá**. Phát hành signed permit `phase3_evaluation` cho Validation. Khóa OP trước Test, sau đó dùng Test scope và signed permit riêng `phase3_independent_test`, đúng OP lock, dataset, checkpoint và config. Dùng runner trong RUNBOOK V12.6. Thiếu một trong các điều kiện thì Official vẫn `NOT_RUN`.
- **Error Catalog**. Giữ 22 locked submissions. Sau signed PTS import mới mở các ca non-Test được release và chưa đủ quyết định độc lập. Với mục tiêu 50 lỗi non-Test, thêm tối thiểu 9 ứng viên hợp lệ kể cả khi cả 41 ca non-Test hiện tại đều được chấp nhận. Số thật cần trích xuất bằng 50 trừ đi số ca non-Test nghiệm thu. Chỉ mining khi có scope, nguồn và checkpoint được phê duyệt.
