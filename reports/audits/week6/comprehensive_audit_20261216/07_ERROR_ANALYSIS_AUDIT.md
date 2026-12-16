# Error catalog và mục tiêu 50 lỗi

Receipt V6 tại `b20872ef840af780098cb5658d22fabf24fc4fc2`, SHA-256 blob `566a0c0310c055d83f882818f5f7c3ebfb00b21b42444d5432b73fc669f700fc`, ghi 60 candidate, 60 pending human review, 0 verified, 0 vi phạm validator được báo và thiếu 50 để đạt mục tiêu. Verified decision và taxonomy distribution rỗng. Checkpoint trong receipt là M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. Split 1 Val, 40 Train, 19 Test. Dấu VALID_INTEGRITY chỉ nói về phạm vi validator được báo. [catalog.json](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/raw/catalog.json)

| Hạng mục | Số lượng hoặc giới hạn |
|---|---|
| Candidate ghi trong receipt | 60 |
| Pending/unverified | 60 trong receipt |
| Human-verified / accepted đủ chuẩn | 0 / 0 |
| Thiếu so với mục tiêu | 50 |
| Rejected và duplicate | NOT VERIFIED. Không có số bằng chứng. |
| PTS HOLD | Ledger V5 ghi 14 case cần reconcile độc lập. HOLD kỹ thuật có thể trùng tập pending. [catalog_pts_holds.csv](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/raw/catalog_pts_holds.csv) |

Manifest đích `runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv` được receipt gắn SHA-256 `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`, nhưng file đích không có tại HEAD và các ref tra theo đường dẫn này. Do đó chưa thể xác minh từng candidate, ảnh, duplicate, ground truth, decision hoặc taxonomy theo row. Không dùng catalog legacy để thay.

Coordinator khôi phục package đã hash, chốt quy tắc PTS/frame và bảo toàn split. Reviewer độc lập đối chiếu clip/evidence, gắn lỗi và lý do theo taxonomy rồi adjudicate khi cần. Chỉ tính ≥50 từ quyết định có provenance. Test cohort phục vụ audit, không dùng để chọn cấu hình.
