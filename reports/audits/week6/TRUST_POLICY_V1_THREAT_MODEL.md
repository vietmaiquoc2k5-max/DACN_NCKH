# Trust Policy v1 — Threat model và kế hoạch kiểm thử đối kháng

**DRAFT.** Tài sản gồm pin và registry, khóa ký, nguồn/GT/split đã duyệt, quyền tiêu thụ Test, log inference, mẫu số FAR và lịch sử quyết định. Entry points gồm CLI, biến môi trường, YAML, receipt, manifest, dataset cache, backend inference và nơi lưu log. Xét caller có quyền sửa đầu vào, producer có lỗi hoặc vượt quyền, key bị lộ, và operator thao tác nhầm. Giả định kênh phân phối pin và máy xác minh do đơn vị quản trị độc lập kiểm soát. Máy hoặc quorum bị chiếm quyền cần quy trình ứng phó và khôi phục ngoài kênh, vượt khả năng bảo đảm của một verifier cục bộ.

| ID | Threat hoặc failure | Ca kiểm thử thiết kế và điều kiện đạt | Requirement |
|---|---|---|---|
| T01 | Caller đưa registry và hash của chính mình | Đưa bundle thay qua CLI, môi trường, protocol hoặc receipt. Verifier dùng duy nhất pin do quản trị phân phối và từ chối bundle thay. | TP-03, TP-06 |
| T02 | Receipt sửa nội dung hoặc signer đúng chữ ký nhưng sai quyền | Sửa một byte, tráo artifact hoặc dùng key hợp lệ thuộc scope khác. Phân biệt hash mismatch, signature invalid và unauthorized. | TP-06, TP-08 |
| T03 | Replay, rollback và mất đồng bộ đồng hồ | Thử permit đã dùng, trùng nonce đồng thời, policy epoch cũ, thời gian ngoài hiệu lực, feed thu hồi quá hạn. Không mở run, ghi lý do. Đọc lại evidence archive theo chế độ audit riêng. | TP-05, TP-07, TP-08 |
| T04 | Reviewer tự khai, hai principal là cùng người hoặc review không độc lập | Tái dùng review, sửa evidence sau ký, stale reviewer, nhãn tổng hợp, hoặc chủ thể tạo artifact tự review. Giữ HOLD, không chuyển GT sang verified. | TP-04, TP-09 |
| T05 | GT bị tráo và PTS sai nguồn | Lặp event ID, tráo video SHA, thiếu mapping clip–source, PTS ngoài biên hoặc sai timebase. Từ chối evidence, giữ nguyên dữ liệu. | TP-09, TP-14 |
| T06 | YAML gắn nhãn val nhưng nạp Test hoặc dữ liệu cũ | Thử glob, symlink/junction, list sửa sau preflight, cache cũ và label đổi byte. Loader từ chối trước inference khi snapshot quan sát khác manifest. | TP-10 |
| T07 | Leakage qua encode, cắt lại hoặc cùng scene | Cùng pixel khác container, gần trùng do resize/crop và cùng source khác clip. Recompute exact identity, đưa near-duplicate hoặc nhóm mơ hồ vào HOLD, giữ split gốc. | TP-10, TP-12 |
| T08 | FAR bị giảm giả do lấy declared duration | Cho một mẫu trong video dài, drop/error, early EOF hoặc gap khi reconnect. Không tính khoảng thiếu, và FAR null nếu coverage không chứng minh được theo quy tắc đã duyệt. | TP-11 |
| T09 | Hai stream có cùng timestamp nhưng khác run | Tráo checkpoint/config/backend/run ID, thay timebase/segment hoặc thiếu frame marker. Không nhận paired coverage. Giữ số đếm đủ provenance cách ly khỏi FAR. | TP-11 |
| T10 | Ghi đè log, fork hoặc rollback log | Cắt chuỗi log, sửa entry, thay head bằng checkpoint cũ. Auditor đối chiếu checkpoint độc lập và phát hiện sai lệch. | TP-13 |
| T11 | Lộ khóa hoặc mất người giữ khóa | Mô phỏng trạng thái thu hồi trong môi trường test được cấp quyền. Chặn permit mới, báo tập receipt chịu ảnh hưởng, lưu history. | TP-07, TP-15 |
| T12 | Nâng test engineering thành kết quả khoa học | Fixture đi qua parser thành công hoặc guard PASS. Báo engineering test riêng. Gate, OP, Phase 3 và scientific acceptance vẫn giữ trạng thái được cấp thẩm quyền. | TP-02, TP-18 |
| T13 | Mở đường legacy khi evidence thiếu | Thiếu policy, registry, evidence blob, ledger hoặc revocation feed. Public entry point dừng, FAR null, adapter không xuất, kết quả có reason code. | TP-14, TP-16 |

Test plan triển khai sau khi policy và môi trường thử được duyệt. Bổ sung positive/negative/golden vectors, test định tuyến cuối-đến-cuối qua CLI, kiểm bất biến inode/snapshot hoặc cơ chế tương đương trên Windows và test đồng thời khi consume permit. Chứng cứ thử tách namespace với hồ sơ chính thức. Không có signer, khóa, receipt hoặc chữ ký thử nào được tạo trong audit thiết kế này.

Các rủi ro còn lại gồm collusion của nhiều vai trò, nhãn sai dù chữ ký hợp lệ, sai khác decode giữa backend và tiếp cận nguồn gốc hạn chế do quyền dữ liệu. Việc giảm rủi ro cần audit độc lập, khóa phiên bản chuẩn decode và review nghiệp vụ có bằng chứng.
