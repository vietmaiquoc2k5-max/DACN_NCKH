# FireWatch Tuần 6 · Kiểm toán commit F01–F12

## Phạm vi và quyết định

**BLOCKED. Scientific Gate vẫn BLOCKED và `phase_3_eligible=false`.** Kết luận
dựa trên source và receipt đã commit, chưa phải kết quả kiểm thử hoặc xác minh
runtime. Tài liệu này ghi lại cuộc kiểm toán chỉ đọc ngày 15/12/2026.

| Hạng mục | Giá trị |
| --- | --- |
| Nhánh GitHub | `week6/technical-closure-20261208` |
| HEAD được kiểm toán | [`30671118b6e86a427f4d82cee8f239ecc2fe3b8d`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/30671118b6e86a427f4d82cee8f239ecc2fe3b8d) |
| Main tại thời điểm audit | `cdb403f8a04036c33702c6ac0b8f73de0d707e0b` |
| Merge base | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| Ahead / behind so với main | 87 / 21 |
| Commit mới từ HEAD tham chiếu | 0 tại thời điểm audit. Hai lần đọc ref đều trùng SHA tham chiếu. |
| Phạm vi đọc | 329/329 Python blob, CI YAML, Dockerfile và Docker Compose. Tree GitHub có 36.531 mục. |

Đã đối chiếu blob hash. Lần đọc đầu tiên của `conftest.py` bị timeout và lần
đọc lại qua GitHub API thành công. `git ls-remote` và kiểm tra ref cuối vòng
đều có exit code 0. Không thực thi code dự án, test, benchmark, inference hay
Phase 3. Không kiểm tra runtime GT hoặc SQLite.

## Ma trận F01–F12

Các đường dẫn đều pin vào HEAD đã audit. `CONFIRMED` nói về hành vi source.
Mỗi kết luận về một run thực tế cần receipt riêng.

| ID | Mức | Trạng thái | Hành vi trong source và bằng chứng còn thiếu |
| --- | --- | --- | --- |
| F01 | P0 | CONFIRMED | `main` gọi audit, inference rồi `update_official_operating_point`. `is_official` chỉ dựa vào FAR giảm ít nhất 50% và exposure đạt 5 giờ. Recall, Delay và Gate authorization không tham gia điều kiện ghi hai OP files. Chưa có run receipt cho việc nhánh `OFFICIAL` từng chạy khi Gate đang BLOCKED. [Week 4 complete, 644–714](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_week4_complete_validation.py#L644-L714) |
| F02 | P0 | CONFIRMED | Code cấp module tự gán `verified` và `annotator_01` cho event có trạng thái khác `verified`, rồi ghi đè canonical GT, snapshot v1.0 và checksum. Không yêu cầu human review receipt. Chưa xác định blob GT nào được tạo bởi phiên bản script này. [Snapshot, 21–67](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/verify_and_snapshot_gt.py#L21-L67) |
| F03 | P0 | CONFIRMED | Event lịch sử có status `verified` và cặp video/label ngoài pending list có thể được xuất vào CSV với literal `annotator_02`, `VERIFIED` và `Dual annotator consensus verified.` Đường này không đọc receipt của reviewer thứ hai. Chưa xác minh row nào từ nhánh này từng được dùng làm attestation. [Phase 3–8 queue, 390–469](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_phase3_to_phase8.py#L390-L469) |
| F04 | P0 | CONFIRMED | `gt_all` dùng `only_verified=False`. Winner dùng `all_gt_evaluation` để xét Recall, xếp theo F1/Delay hoặc chọn cấu hình có recall drop nhỏ nhất. `pending_verification` có thể tác động đến lựa chọn. Literal `HOLD` nằm ngoài tập trạng thái loader chấp nhận. Chưa có run record để so winner khi bỏ pending. [Tải GT, 206–223](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/ablation_validation_recall.py#L206-L223) · [Selection, 384–423](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/ablation_validation_recall.py#L384-L423) · [Loader, 180–209](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/src/event_eval.py#L180-L209) |
| F05 | P1 | CONFIRMED | Week 4 manifest ghi cứng `PASS / SUFFICIENT_NEGATIVE_EXPOSURE`. Unified evaluator dùng 5 giờ inference để đặt `PASS`. Các trạng thái này không được bind với Gate hoặc signed eligible intervals. [Manifest, 167–203](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_week4_complete_validation.py#L167-L203) · [Unified evaluator, 497–508](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/evaluate_negative_dataset_unified.py#L497-L508) |
| F06 | P1 | CONFIRMED | Khi video thiếu baseline episode count, Phase 3–8 có thể dùng `pipeline_a_frame_alarms`, trong khi B2 đếm confirmed FIRE/SMOKE events. So sánh FAR có thể lệch đơn vị. Chưa biết video nào từng dùng fallback. Ảnh hưởng trực tiếp đến phép ghép Recall/Delay chưa được xác minh. [Phase 3–8 FAR, 197–240](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_phase3_to_phase8.py#L197-L240) |
| F07 | P1 | CONFIRMED | Unified FAR trả `0.0` khi mẫu số bằng 0. Reconciliation thử artifact cũ và có thể mặc định `0.0` nếu dữ liệu FAR thiếu. Event evaluator dùng lỗi hoặc `None` kèm blocker tùy chế độ. Cần raw numerator và denominator để diễn giải từng số 0 đã xuất. [Unified FAR, 442–459](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/evaluate_negative_dataset_unified.py#L442-L459) · [Reconciliation, 183–215](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/reconcile_scientific_operating_point.py#L183-L215) · [Event evaluator, 695–724](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/src/event_eval.py#L695-L724) |
| F08 | P1 | CONFIRMED | Bốn writer production có đích canonical trực tiếp, đều có thể ghi đè. Register ghi ở cấp module. Chưa tìm thấy writer trực tiếp thứ năm; đích có thể được truyền động vẫn chưa xác minh. [Register, 68–82](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/register_negative_videos.py#L68-L82) · [SHA updater, 158–193](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/update_negative_manifest_full_sha256.py#L158-L193) · [Week 4 complete, 141–203](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_week4_complete_validation.py#L141-L203) · [Phase 3–8, 25–84](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_phase3_to_phase8.py#L25-L84) |
| F09 | P1 | PARTIALLY MITIGATED | Recovery tách scope, dùng duration audit và đối chiếu hai reviewer ID khác nhau, consensus theo CSV và exposure. OP giữ `official_promotion_allowed=False`. Vẫn thiếu signed ledger bind source SHA, interval, reviewer có thẩm quyền, revision và coverage ghép cặp. [Exposure, 262–328](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_phases4_to_8_recovery.py#L262-L328) · [OP, 375–385](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_phases4_to_8_recovery.py#L375-L385) |
| F10 | P2 | PARTIALLY MITIGATED | Val OP tách primary và secondary all-GT. Tên primary hẹp hơn phép lọc vì loader nhận cả `verified` và `cross_verified`. Có test consumer theo filename. Chưa tìm thấy production consumer trực tiếp dùng secondary để promote; F04 là một runner khác. [Val OP, 194–238](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/evaluate_validation_operating_point.py#L194-L238) · [Test consumer](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/tests/test_scientific_validation_integrity.py#L373) |
| F11 | P2 | NOT VERIFIED | Exporter lọc Test IDs và verified GT, có thể dùng tham số mặc định khi thiếu provisional Val candidate. Test artifact có timestamp 09/11/2026 UTC; OP artifact vẫn `PROVISIONAL`. Thiếu lock receipt bind config hash, dataset fingerprint, checkpoint và timestamp trước Test. Chưa có bằng chứng Test được dùng để tuning. [Exporter, 31–75](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/export_locked_test_evaluation.py#L31-L75) · [Test artifact](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/runs/benchmarks/week4_final/locked_test_evaluation.json#L1-L27) · [OP lock blockers](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/runs/benchmarks/week4_final/operating_point.json#L34-L48) |
| F12 | P2 | CONFIRMED | Sync đọc summary và hashes hiện có, dùng fallback số liệu viết cứng và gán `PASS / SUFFICIENT_NEGATIVE_EXPOSURE`. Benchmark và hai OP files được mở `w`. Hash hiện tại chưa bind metric được giữ lại với raw run trước đó. [Metric sync, 125–209](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/sync_week4_metrics.py#L125-L209) |

## Writer và đường gọi

| Đích | Writer và đặc điểm |
| --- | --- |
| Canonical GT, snapshot v1.0 và checksum | `verify_and_snapshot_gt.py` ghi cấp module bằng `w`. Migration `standardize_ground_truth_v1_1.py` hiện thoát và từ chối tái tạo v1.1. |
| SQLite review và GT dẫn xuất | Studio repository ghi revision theo actor/owner. Studio export, single-review export, bbox export, Week 4 docs, Week 4 final scientific, Week 4–5 human GT audit và recovery toolkit xuất candidate/derived data với các đích riêng. CSV queue Phase 3–8 có rủi ro attestation mô tả ở F03. |
| Canonical negative manifest | Register, SHA updater, Week 4 complete và Phase 3–8. Bốn writer trực tiếp có thể ghi đè; các fixture và manifest dẫn xuất được loại khỏi số đếm. |
| Gate/review receipts | `validate_week6_gate.py`, `validate_week6_validation_reviews.py`. Gate JSON dùng file tạm và `os.replace`; ghi cùng đích vẫn có thể thay receipt. Human review package có writer exclusive `x`. |
| OP và metric artifacts | Week 4 complete; Phase 3–8 và recovery; unified, full-frame và final negative evaluators; Val ablation, Val OP, OP with negatives, reconciliation, Locked Test exporter; Week 4 benchmark, scientific evaluation, consistency và sync. Một số đích cố định có thể bị ghi đè khi chạy lại. |

Phạm vi các đích được tạo động qua CLI, import hoặc subprocess chưa được xác minh đầy đủ.

```text
Week 6 ablation -> kiểm tra split -> measured path -> trusted permit guard
Week 4 complete -> audit -> ghi manifest -> inference/FAR -> OP update
Phase 3–8 -> ghi manifest -> tái tính metric -> xuất review queue và report
Val recall ablation -> verified GT + all-GT -> chấm biến thể -> winner all-GT
Import verify_and_snapshot_gt -> đổi status/annotator -> GT + snapshot + checksum
Import register_negative_videos -> ghi canonical negative manifest
```

Guard của Week 6 chặn measured path khi thiếu trusted permit. Các chuỗi lịch sử
ở trên có điểm vào riêng và có thể tạo artifact ngoài phạm vi của guard.
Chưa có bằng chứng chúng có thể cấp permit được Gate validator chấp nhận.
[Week 6 guard và caller](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/scripts/run_week6_ablation.py#L47-L107)

## Tính hợp lệ khoa học và điều kiện nghiệm thu

| Hạng mục | Bằng chứng đã commit |
| --- | --- |
| Positive GT | 0/5 agreed. Giá trị `verified` lịch sử hoặc literal reviewer không thay thế receipt độc lập. |
| Negative GT và exposure | 0/13 verified và 0/18.000 giây admissible. Còn thiếu signed eligible interval ledger. |
| FAR | UNDEFINED ở phạm vi khoa học với eligible exposure bằng 0. FAR diagnostic và fallback `0.0` chưa chứng minh mức giảm MT3. |
| Recall và Delay | Cần verified GT, event matching, timeline và lineage checkpoint/input đúng với run trước khi nghiệm thu. |
| OP lock và Test independence | NOT VERIFIED cấp run. Lọc Test IDs riêng chỉ xác định scope của exporter. |
| Gate | Receipt Recovery V1 ngày 12/12/2026 UTC ghi `BLOCKED` và `phase_3_eligible=false`. Còn blocker trust root/signature policy, split/checkpoint lineage và positive signed attestations. |

[Recovery V1 Gate receipt, summary](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1-L13) · [Exposure reconciliation](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L286-L295) · [Active blockers](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/30671118b6e86a427f4d82cee8f239ecc2fe3b8d/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L335-L342)

Ưu tiên xử lý F02, F03, F01, F04 và F05. Cần người có thẩm quyền đối chiếu
review độc lập với source SHA, xác nhận interval ledger và chữ ký, xác định
writer của các artifact lịch sử, và cung cấp receipt bind OP lock trước Test.
Báo cáo này chưa đủ để nghiệm thu Tuần 6 hoặc mở Phase 3.
