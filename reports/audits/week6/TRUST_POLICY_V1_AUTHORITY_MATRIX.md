# Trust Policy v1 — Ma trận thẩm quyền

**DRAFT · Chờ phê duyệt.** Các hàng mô tả vai trò đề xuất. Danh tính, người thay thế, số người ký, quorum, custody và phạm vi ủy quyền vẫn cần được phê duyệt bằng văn bản. Mỗi vai trò được cấp cho một principal đã xác minh, trong phạm vi corpus, loại chứng cứ, môi trường và khoảng hiệu lực cụ thể. AI có thể hỗ trợ phát hiện bất thường hoặc chuẩn bị gói review.

| Quyết định hoặc tác vụ | Soạn / tạo | Xác nhận độc lập | Phê duyệt hoặc ký | Triển khai / audit |
|---|---|---|---|---|
| Policy, phạm vi, schema và tiêu chí khoa học | Phụ trách nghiên cứu, bảo mật, quản trị dữ liệu | Audit khoa học và bảo mật | Phụ trách nghiên cứu phê duyệt nội dung khoa học, chủ thể quản trị được bổ nhiệm phê duyệt trust root và quy trình khóa | Release engineer phân phối bản đã phê duyệt, auditor tái kiểm |
| Bootstrap, signer/reviewer registry | Quản trị danh tính và khóa | Kiểm danh tính, phân quyền, xung đột lợi ích | Bên quản trị trust root ký policy bundle theo quorum đã duyệt, phụ trách nghiên cứu duyệt vai trò khoa học | Release engineer phân phối pin qua kênh độc lập, auditor kiểm pin |
| Rotation, thu hồi, khôi phục | Quản trị khóa hoặc đội ứng phó | Người quản trị thứ hai kiểm xác nhận sự kiện | Quorum theo policy, ủy quyền khẩn cấp chỉ gồm suspend/chặn | Vận hành phân phối bản thu hồi, auditor xác định replay window và tác động |
| Nguồn, quyền sử dụng, split | Custodian lập inventory, lưu bằng chứng nguồn | Auditor rà quyền, duplicate, leakage và Test custody | Người chịu trách nhiệm dữ liệu ký manifest, phụ trách nghiên cứu phê duyệt membership | Loader nhận snapshot bất biến, auditor so tập mẫu |
| GT dương / âm, cross-review | Người quản lý dữ liệu cấp gói, hai reviewer review độc lập | Hai reviewer xác thực nội dung, nhãn, biên PTS và bằng chứng | Mỗi reviewer ký review của mình, người phân xử độc lập xử lý bất đồng theo quyền được cấp, chủ thể khoa học ký release GT | Custodian lưu phiên bản, audit kiểm trace |
| Coverage, baseline/temporal | Run producer tạo manifest và log frame | Auditor chạy đối soát provenance và vùng phủ | Signer có quyền attestation ký coverage receipt trong phạm vi run, chủ thể khoa học quyết định admissibility | Scorer chỉ dùng interval được chứng minh, audit kiểm mẫu số chung |
| Train/Val export | Custodian chuẩn bị inventory, operator materialize | Reviewer được cấp quyền xác nhận nguồn, pixel, scene và split | Signer Train/Val ký đúng release sau khi có review hợp lệ | Adapter kiểm evidence, auditor tái tính hash và nhóm |
| Validation Gate / Phase 3 | Gate producer tổng hợp chứng cứ | Auditor tái dựng evidence chain và kiểm ngưỡng hiện hành | Signer có quyền ký receipt Gate, người phụ trách nghiên cứu phê duyệt phiên chạy riêng theo scope | Runner xác minh receipt và permit, audit theo dõi consumption |
| Nghiệm thu / công bố | Nhóm nghiên cứu lập báo cáo | Auditor thẩm định metric và giới hạn sử dụng | Phụ trách nghiên cứu quyết định nghiệm thu, chủ dữ liệu duyệt quyền công bố | Release engineer chỉ thực hiện phạm vi đã được duyệt |

**Phân tách nhiệm vụ đề xuất.** Producer không tự làm reviewer độc lập hoặc người phê duyệt artifact của mình. Hai reviewer là hai người thực tế khác nhau, xác minh bằng principal nội bộ, không dựa trên tên hiển thị. Người phân xử không phải một trong hai reviewer của mục tranh chấp. Phát hiện thiếu người, quyền chồng lấn hoặc xung đột chưa giải quyết thì hồ sơ ở HOLD. Tài khoản dịch vụ chỉ ký attestation máy trong phạm vi được cấp, không thay chữ ký review của con người. Mọi ngoại lệ phải qua quy trình policy version mới và review độc lập.

Đối chiếu yêu cầu TP-04, TP-06, TP-07, TP-09, TP-15 và TP-19 trong [Requirements CSV](TRUST_POLICY_V1_REQUIREMENTS.csv).
