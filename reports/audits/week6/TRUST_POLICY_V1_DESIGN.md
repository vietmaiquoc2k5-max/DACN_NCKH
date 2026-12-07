# FireWatch Trust Policy v1 — Independent Trust Root & Evidence Governance

**DRAFT · AUDIT & DESIGN ONLY · 30/11/2026 (UTC+7).** Tài liệu này đề xuất thiết kế cho người phụ trách nghiên cứu xem xét. Validation Gate hiện **BLOCKED**, `phase_3_eligible=false`. Phase 3 **NOT RUN**. Kết quả **59 passed, 1 deselected** thuộc lần kiểm thử engineering trước và được ghi nhận theo báo cáo trước. Chưa chạy lại test trong audit thiết kế. Validation/Test disjoint vẫn **NOT VERIFIED** trong phạm vi lần chạy đó.

## 1. Mục đích và phạm vi

Chứng minh ai được quyền xác nhận GT, split, input Train/Val, coverage và phiên chạy, rồi ràng buộc chứng cứ đó tới đúng byte và dữ liệu được tiêu thụ. Phạm vi gồm research, staging và production với authority tách biệt. Receipt chỉ được dùng trong corpus, môi trường và thao tác đã được cấp quyền. Gate và quyết định nghiệm thu khoa học là các kiểm soát độc lập. [TP-01, TP-02](TRUST_POLICY_V1_REQUIREMENTS.csv)

| Lớp | Câu hỏi | Bằng chứng |
|---|---|---|
| INTEGRITY | Byte hoặc tập mẫu có thay đổi? | Digest, inventory và snapshot được đối chiếu |
| AUTHENTICITY | Ai ký phát biểu này? | Chữ ký hợp lệ, key ID liên kết principal xác minh |
| AUTHORIZATION | Principal được quyền nói gì, ở đâu, khi nào? | Role, scope, hiệu lực và thu hồi từ policy độc lập |
| SCIENTIFIC VALIDITY | Có đủ chứng cứ để kết luận? | Review độc lập, protocol, GT, membership, coverage và ngưỡng đề cương |

**Trust root** là tập public key/pin và quy tắc quorum do một đơn vị quản trị được bổ nhiệm xác nhận ngoài artifact. **Policy bundle** là bộ policy, registry và metadata thu hồi có ký. **Receipt** là phát biểu đã ký về một subject. **Permit** là quyền thực thi có scope, thời hạn và ledger chống replay. **Evidence** là artifact có digest và bản ghi nguồn. **PTS** là presentation timestamp biểu diễn bằng tick nguyên cùng timebase hữu tỷ.

## 2. Phạm vi audit và hiện trạng

| Worktree | Branch và HEAD | Trạng thái trước/sau |
|---|---|---|
| `D:\DACN_NCKH_RELEASE_WEEK6_COMPLETE` | `release/week6-complete-selective` · `0275afeb5456428fe88ea9ca71021404f7ad8a67` | 10 staged (7 A, 3 M), 0 unstaged/untracked ngoài ignore |
| `%LOCALAPPDATA%\Temp\FireWatchWeek6P1Safeguards` | `hardening/week6-p1-fail-closed` · `0275afeb5456428fe88ea9ca71021404f7ad8a67` | 2 modified unstaged, 4 untracked, 0 staged |
| `D:\DACN_NCKH` | `fix-4` · `ebf228043e1b7049821c0fbbd5acc35f032df123` | 2 modified unstaged, 5 báo cáo untracked trước audit. Bốn tài liệu draft mới là thay đổi duy nhất của audit. |

Dùng `git --no-optional-locks status --porcelain=v1 -z -uall`, `git branch --show-current`, `git rev-parse HEAD`, `git ls-files --stage -z` và `git diff --cached --binary --full-index --no-ext-diff --no-textconv --no-renames`. So sánh SHA-256 raw index, staged diff và từng file thay đổi trước/sau. Release candidate có staged diff `6f673db63aecdfdab54545ef68602cd4dec0f64c3c6bea25f9fff79d3d09302a`, raw index `4aaee5c4715eb1a0391e06364ca6118874f88cc310c2cd758c0903a6d1396acf`. Hardening có raw index `26a9ff5eb7ce84b8c34f6d96295797fc894f83fae55f8d210d7c6c83d317ac25` và staged diff rỗng. Gate receipt SHA-256 `ccffb8a251e5d9b2f95a3b1a553d77c887c03e672df35042b6af87d3f2a2a61c`. Hash của bốn đầu ra được ghi trong báo cáo bàn giao sau khi chốt file.

| Khu vực | Hiện trạng và giả định | Failure mode / quyết định cần có |
|---|---|---|
| Gate | Gate audit kiểm artifact và sinh JSON có trạng thái, provenance, hash, script version. Không thấy trường signer, signature, validity hoặc policy digest trong receipt hiện tại. Runner candidate dựa vào JSON do caller chọn; hardening từ chối ngay cả claim PASS. | Receipt có thể nhất quán về hash nhưng sai thẩm quyền hoặc sai dữ liệu thực chạy. Phê duyệt pin, vai trò signer và permit. |
| GT và cohort | Candidate đếm nhãn `cross_verified` từ GT do protocol chọn. Cohort kiểm hai chữ ký nhưng context cung cấp registry lẫn hash kỳ vọng. PTS và reviewer evidence có trường khai báo. Hardening báo dữ liệu invalid/trùng ID và luôn chặn GT verified. Hai file cohort vắng mặt tại hardening. | Tráo GT, ký theo registry caller-controlled, dùng tên reviewer tự khai hoặc mapping PTS sai. Cần registry độc lập, review ký và source-time evidence. |
| Membership | Protocol ghi digest dataset và GT. YAML dùng đường dẫn list/thư mục, runner candidate đưa `data_yaml` và tên split cho loader. Handoff là manifest pilot, chưa chứng minh nội dung loader thực dùng. | Cache cũ, path alias hoặc list khác có thể làm Test đi vào val. Cần snapshot và equality check ở loader. |
| Coverage | Candidate ghép frame key rồi dùng toàn bộ thời lượng khai báo. Hardening giữ số đếm và trả FAR null. `src/event_eval.py` dùng onset match và matcher chung; candidate sửa augmentation, hardening giữ matcher base. | Frame key trùng chưa chứng minh cùng run hay khoảng được inference. Phê duyệt chuẩn coverage và phạm vi hai stream. |
| Adapter | Candidate nhận cờ approval, hash receipt/manifest/protocol và dùng pixel/source/scene do manifest khai. Hardening dừng trước khi đọc asset/ghi metadata. | Hai encode cùng pixel hoặc reviewer không có quyền có thể bị coi là đủ chứng cứ. Phê duyệt decode profile, lineage và reviewer authority. |
| Test | Candidate kiểm timing, paired keys, hash và review bằng fixture. Test hardening kiểm từ chối. Regression catalog có test riêng cũng cần dữ liệu thật. | Kết quả fixture chỉ hỗ trợ kiểm behavior. Chưa chứng minh authority, split hoặc valid FAR của corpus. |

### Nguồn đã đọc

- Release candidate và hardening: `scripts/run_week6_ablation.py` (47, 69/65, 208 candidate), `scripts/week6/prepare_model_inputs.py` (9 candidate, 6 hardening), `src/week6_event_metrics.py` (91, 127 candidate, 118, 136 hardening), `src/event_eval.py` (544, 584). Candidate riêng có `src/week6_cohort.py` (82, 124, 210, 240).
- Test trong cả hai khi hiện diện: `tests/test_week6_ablation_execution_guard.py`, `tests/test_week6_event_metrics.py`, `tests/test_week6_model_inputs.py`, `tests/test_week4_event_eval.py` (322–335, catalog). `tests/test_week6_cohort.py` hiện diện ở candidate.
- Code và schema workspace gốc: [Gate producer](../../../scripts/validate_week6_gate.py#L639), [Error catalog](../../../scripts/extract_week6_error_cases.py#L24), [protocol](../../../configs/experiments/week6_protocol.yaml#L43), `data.yaml`, `data_dfire.yaml`, `data_vn.yaml`, `handoff/week5/dataset_manifest.json`, `data/ground_truth/events.jsonl` và `runs/audits/week6/validation_gate_result.json`. Đọc schema từ dữ liệu hiện có, không chép nội dung nhạy cảm.
- Repository và nghiên cứu: [README](../../../README.md), [GT cross-review](../../../docs/ground_truth_cross_validation_report.md#L10), [Week 6 readiness](../../../docs/WEEK6_EXPERIMENT_READINESS.md), [protocol reconciliation](../../../week6_protocol_reconciliation.md), [acceptance audit](WEEK6_FINAL_ACCEPTANCE_AND_REMAINING_BLOCKERS.md), [reproducibility audit](WEEK6_REPRODUCIBILITY_EVIDENCE_CLOSURE.md) và [đề cương](../../../DeCuong_NCKH_PhatHienChay_Camera.docx), mục 6 và bảng chia tập. Tìm repository rules và lịch sử ref đã có cục bộ. Không tìm thấy `AGENTS.md` áp dụng tại workspace hoặc registry signer/reviewer đã được phê duyệt trong phạm vi đọc. Lịch sử `1d9807b2` và `ebf22804` ghi implementation signature preflight. Các commit không chứng minh quyết định cấp quyền.

## 3. Trust boundary và quản trị policy

```mermaid
flowchart LR
    A["Phụ trách nghiên cứu + quản trị trust"] --> B["Phê duyệt policy, registry và bootstrap ngoài caller"]
    B --> C["Pin trong cấu hình quản trị của verifier"]
    C --> V["Verifier + trusted time + revocation + replay ledger"]
    D["Caller, YAML, receipt và producer payload"] --> V
    R["Reviewer độc lập"] --> E["Signed GT, source, membership và run evidence"]
    E --> V
    V --> G["GT/split identity + loader snapshot check"]
    V --> I["Coverage check + paired PTS"]
    G --> P["Gate/permit check trước model hoặc export"]
    I --> F["Verified exposure hoặc FAR null"]
    V --> L["Decision log và checkpoint độc lập"]
```

Caller, YAML và artifact có thể đề xuất subject để xác minh. Verifier lấy root từ đường dẫn quản trị cố định, ACL tách quyền, không nhận pin/root override qua CLI, env hay nội dung policy đầu vào. Hồ sơ bootstrap gồm nguồn bàn giao, fingerprint xác minh ngoài kênh, người phê duyệt, scope môi trường và thời điểm kích hoạt. Quản trị giữ trust root riêng khỏi key ký hằng ngày. Sơ đồ quyền và phân tách trách nhiệm ở [Authority Matrix](TRUST_POLICY_V1_AUTHORITY_MATRIX.md). [TP-03, TP-04](TRUST_POLICY_V1_REQUIREMENTS.csv)

Bundle dự kiến có `policy_id`, `schema_version`, `policy_version`, `epoch` tăng đơn điệu, `previous_bundle_sha256`, `effective_from/to`, `signer_registry_sha256`, `reviewer_registry_sha256`, `revocation_snapshot_sha256` và chữ ký quorum. Verifier kiểm floor cục bộ, freshness, supported schema và chuỗi chuyển tiếp. Archive có thể xác minh lịch sử kèm trạng thái thu hồi tại từng thời điểm; kết quả archive không cấp permit mới. Thay policy cần đề xuất, review khoa học và bảo mật, biên bản quyết định, phát hành branch/snapshot theo quyền đã duyệt và audit bản triển khai. [TP-05, TP-15](TRUST_POLICY_V1_REQUIREMENTS.csv)

Registry đề xuất chứa principal ID ổn định, key ID/fingerprint, record tham chiếu xác minh danh tính, role, môi trường/corpus, allowed actions, hiệu lực UTC, trạng thái và phê duyệt ủy quyền. Reviewer registry thêm nhóm xung đột và điều kiện độc lập. Chỉ xuất ID tham chiếu vào log thông thường. Rotation có chữ ký chuyển tiếp hoặc xác minh ngoài kênh theo quy trình đã duyệt, khóa mới không kế thừa quyền ngoài phạm vi. Thu hồi ghi key ID, sequence, thời điểm hiệu lực, lý do phân loại và khoảng có khả năng bị ảnh hưởng. Khi mất khóa hoặc nghi compromise, suspend, thu hồi, kiểm lại receipt liên quan và phát hành attestation mới sau review nếu cần. Thiếu feed thu hồi hoặc trusted time có freshness đã được phê duyệt thì chặn hoạt động. [TP-06, TP-07](TRUST_POLICY_V1_REQUIREMENTS.csv)

## 4. Schema đề xuất và kiểm tra

### Receipt envelope và permit

Bản draft đề xuất chữ ký trên **byte payload UTF-8 chính xác**, kèm domain/schema riêng cho từng loại receipt. Envelope mang payload byte, digest SHA-256, signature entries `{key_id, algorithm, signature}` và media type. Validator giới hạn kích thước, yêu cầu schema nghiêm ngặt, từ chối duplicate JSON keys và thuật toán ngoài allowlist. Thuật toán và wire format cần phê duyệt trước khi triển khai. Payload tối thiểu:

- `receipt_id, receipt_type, schema_version, issuer_principal, issued_at, not_before, expires_at`.
- `policy_id, policy_version, policy_epoch, policy_sha256` đối chiếu với bundle độc lập.
- `subject` chứa `dataset_id, dataset_sha256, membership_sha256, protocol_id, protocol_sha256`, cùng artifact refs theo role, digest, byte size và locator quản trị. Canonical subject đối chiếu đúng hồ sơ đang dùng. Receipt Phase 3 thêm GT, cohort, checkpoint/config và permit scope. Receipt Train/Val thêm inventory ảnh/nhãn và review refs.
- `scope` gồm audience/verifier, environment, allowed action, split, project/corpus và run khi áp dụng. `decision`, `evidence_refs` và `supersedes` có kiểu dữ liệu xác định theo receipt type.
- Permit có `execution_id, nonce, gate_receipt_sha256`. Consume atomic theo audience và scope ngay trước side effect trên snapshot đã bind. Re-read phục vụ audit không consume permit. Resume chỉ theo policy đã phê duyệt, sau khi xác minh lại snapshot và phạm vi quyền.

Verify pin/bundle → schema và digest → signature → authority, expiry, revocation, scope → artifact và actual membership → applicable scientific rules → consume permit. Receipt thiếu, sai schema, expired, revoked, sai scope hoặc policy quá cũ đều dừng. [TP-08](TRUST_POLICY_V1_REQUIREMENTS.csv)

### Ground Truth và review

Đề xuất key duy nhất `(dataset_version, event_id)`, phát hiện ID trùng trước đếm theo video. Mỗi record có `video_id, source_id, source_sha256, clip_sha256, camera_id, split_manifest_sha256, label, track_or_event_scope`, `onset_pts, offset_pts, timebase, segment_id, decode_receipt_sha256, source_mapping_sha256`, cùng `evidence_refs` có digest/type. Biên phải nằm trong segment và nguồn đã pin, mapping clip sang nguồn phải tái dựng được. Event ID của dữ liệu legacy thiếu cần được khớp và phê duyệt, không chỉnh trực tiếp trong audit. Review entries riêng gồm reviewer principal, decision, label/timing được review, thời điểm UTC, evidence digest và detached signature tham chiếu đúng event revision. Hai reviewer kiểm độc lập. Tranh chấp nhãn, nguồn hoặc biên thời gian giữ HOLD, lưu cả hai bản review và quyết định phân xử mới. Chênh onset áp dụng quy tắc hiện hành được phê duyệt, reconciliation nêu ≤0,5 s. Công cụ và AI có thể gợi ý. Chỉ người có quyền quyết định GT, với audit trail. [TP-09](TRUST_POLICY_V1_REQUIREMENTS.csv)

### Validation membership và loader

Nguồn sự thật đề xuất là **split manifest versioned, ký và phê duyệt**, với Test do custodian độc lập kiểm soát. Mỗi sample có ID, split, source/video/scene group, PTS/frame khi phù hợp, image/label digest và logical asset ID. Bind release dataset, parent source, protocol, GT và split manifest bằng digest. Giữ Test gốc của D-Fire, tách Val từ Train gốc theo đề cương (10%) và phê duyệt inventory cụ thể để tái lập. Giữ split VN theo video theo đề cương 60/20/20, cùng video không vượt split. Không tự sửa split khi phát hiện leakage.

Resolve YAML, list, path, glob và junction theo cùng semantics và phiên bản loader; reject remote/mutable source nếu chưa được cấp quyền. Materialize snapshot bất biến hoặc kiểm digest trên cùng file loader sử dụng, vô hiệu cache không bind, so tập sample ID và digest thực đọc với manifest và chặn thiếu, thừa, duplicate hay đọc Test trước model. Log ID/digest có kiểm soát truy cập. Preflight CSV/YAML hash đơn lẻ chưa chứng minh loader ràng buộc đúng dữ liệu. [TP-10](TRUST_POLICY_V1_REQUIREMENTS.csv)

### Inference coverage và FAR

`RunEvidence` đề xuất có `run_id, dataset_sha256, membership_sha256, protocol_sha256, checkpoint_sha256, resolved_config_sha256, backend, backend_version, code/env identity`. Mỗi stream bind source/video/clip SHA, segment, expected sampling cadence theo protocol, decode/EOF, clock mapping và ledger frame có `frame_index, pts_ticks, timebase, decode_status, inference_status` cùng timestamp lỗi hoặc reconnect. Ledger lưu digest của output, log và phân đoạn. Proof phải có expected-versus-observed keys đáng tin cậy. Một timestamp tại đầu và cuối không chứng minh vùng giữa.

Tạo các khoảng nửa mở trên timeline nguồn đã xác minh. Loại PTS discontinuity, drop, decode/inference lỗi, reconnect và phần chưa chứng minh khỏi interval ledger. Không nối qua gap hoặc suy từ duration. Khi so baseline/temporal, dùng phần giao của khoảng âm được duyệt và vùng phủ chứng minh được cho cả hai, hợp các khoảng trùng cùng nguồn trước khi cộng. Quy tắc cho phép đánh giá partial coverage, cadence/tolerance và event qua biên phải được duyệt trước. Nếu chưa đủ proof hoặc không có mẫu số dương, FAR và FAR reduction là null. Nếu đủ, FAR lấy số false-alarm event admissible chia giờ exposure xác minh. Baseline FAR bằng 0 thì tỷ lệ giảm undefined. Giữ observed counts, dropped/errors, unknown intervals và lý do loại; trường unknown để null. [TP-11](TRUST_POLICY_V1_REQUIREMENTS.csv)

### Pixel, source và scene

Giữ `byte_sha256` cho byte file. Đề xuất exact pixel hash trên domain tag có version, width/height và buffer RGB 8-bit row-major theo thứ tự đã quy định. Pin decoder/version; áp dụng orientation theo metadata, chuyển ICC sang sRGB theo profile cố định; công bố quy tắc alpha và định dạng nhiều frame; từ chối trường hợp chưa được chuẩn hóa. Tính trước resize/letterbox và lưu digest khác cho preprocessing nếu cần. Dùng kích thước header mã hóa bất biến và đủ delimiter để tuple không mơ hồ. Kiểm bằng golden vectors đa nền tảng. Các encode mất dữ liệu có thể cho pixel khác, nên dùng near-duplicate search có version, ngưỡng đã duyệt và review thủ công, không tự đổi split.

`source_group` dựa trên acquisition record, parent digest và clip/time mapping. `scene_group` dựa trên context capture được phép, sequence/time và review có evidence. Tìm duplicates theo byte, pixel, parent source và near-duplicate candidates trước split/export. Giữ HOLD khi group mơ hồ hoặc conflict chưa xử lý, kể cả trường hợp claim do manifest tự khai. [TP-12](TRUST_POLICY_V1_REQUIREMENTS.csv)

## 5. Audit log, fail-closed và migration

Log append-only ghi sequence, previous hash, policy/registry/revocation digest, receipt, subject, action, actor role, UTC, reason code, decision và snapshot/permit ref. Định kỳ ký checkpoint trên kho độc lập, giới hạn truy cập, theo dõi fork/rollback và lưu retention theo thẩm quyền dữ liệu. Tách dữ liệu cá nhân, secret và asset khỏi log; dùng reference thay nội dung. Nếu log hoặc ledger bắt buộc không ghi được, chặn side effect. [TP-13](TRUST_POLICY_V1_REQUIREMENTS.csv)

| Trạng thái đề xuất | Hành vi |
|---|---|
| `TRUST_POLICY_UNAVAILABLE`, `REVOCATION_STALE`, `POLICY_ROLLBACK` | Chặn Phase 3 và export, không tin override |
| `RECEIPT_MISSING/INVALID/EXPIRED/REVOKED`, `SIGNER_UNAUTHORIZED`, `WRONG_SCOPE`, `REPLAY` | Từ chối yêu cầu, giữ chứng cứ để audit |
| `GT_HOLD`, `REVIEW_AUTHORITY_MISSING`, `MEMBERSHIP_MISMATCH` | Chặn use, không tự chuyển trạng thái hoặc đổi split |
| `COVERAGE_UNAVAILABLE` | FAR null; giữ số đếm có provenance và unknown fields |
| `EVIDENCE_VERIFIED` | Ghi kết quả theo scope đã xác minh. Scientific acceptance và execution permit vẫn có quyết định riêng. |

Migration đề xuất: (1) Giữ guards và freeze reference hiện tại. (2) Lập inventory legacy và đánh dấu unverified hoặc historical. (3) Phê duyệt authority, schema, transport và chuẩn science. (4) Viết verifier và shadow audit chỉ đọc, đối chiếu actual loader và interval ledger. (5) Chạy kế hoạch adversarial đã phê duyệt, review lệch và báo cáo độc lập. (6) Trình human decision cho từng scope, sau khi Gate hợp lệ theo protocol hiện hành. Không tạo receipt hồi tố bằng cách nâng trạng thái evidence cũ. [TP-14–TP-17](TRUST_POLICY_V1_REQUIREMENTS.csv) · [Threat model](TRUST_POLICY_V1_THREAT_MODEL.md)

## 6. Đề cương và acceptance

| Mục tiêu | Tiêu chí trong đề cương | Vai trò của policy |
|---|---|---|
| MT1 | ≥20 video dương, ≥5 giờ âm tính có nhiễu, ≥1.000 frame Việt Nam gán nhãn | Chứng minh rights, source, GT, scope và split. Giờ âm corpus và FAR exposure admissible được báo theo từng phạm vi. |
| MT2 | ≥4 detector, 2 baseline, hướng tới D-Fire Test mAP@0.5 ≥0,75 | Bind checkpoint, config và split; bảo vệ Test khỏi tuning. |
| MT3 | FAR giảm ≥50%, event recall giảm ≤5 điểm phần trăm, mean delay ≤10 s | Chỉ so trên cùng scope admissible có coverage và GT đủ review. |
| MT4 | So 3 chiến lược, VN mAP@0.5 tăng ≥5 điểm và D-Fire giảm ≤2 điểm | Chứng minh split/replay, label lineage và metric run. Pilot đã báo cáo dưới ngưỡng. |
| MT5 | ≥4 camera, GPU ≥15 và CPU ≥5 FPS/luồng sau export phù hợp, ảnh đến điện thoại ≤5 s từ xác nhận; 1 bản thảo khoa học | Bind backend, workload, timestamp và alert delivery trước khi kết luận. |

**Design complete** khi 19 yêu cầu có owner, evidence, test và điều kiện PASS/FAIL, kèm threat model, authority matrix và review packet. **Implemented** cần verifier, loader/coverage checks và cơ chế log thật. **Tested** cần test dự kiến chạy trong môi trường được duyệt. **Verified** đòi chứng cứ production được kiểm tra độc lập và tái dựng. **Scientifically accepted** cần Gate, phạm vi, chỉ tiêu và quyết định bằng văn bản. [TP-18](TRUST_POLICY_V1_REQUIREMENTS.csv)

### Quyết định cần người có thẩm quyền

1. Ai giữ trust root, ai thay thế, quorum nào cho bootstrap và rotation, kênh phân phối pin và cơ chế thu hồi quá hạn?
2. Ai cấp quyền signer, reviewer và adjudicator, theo corpus/scope nào, tiêu chí độc lập và xung đột lợi ích gì?
3. Phê duyệt thuật toán, wire schema, trusted time, TTL, replay ledger, resume và quy trình ứng phó key compromise nào?
4. Manifest nào là nguồn sự thật, ai quản Test, bản chia D-Fire/VN nào được pin và quy trình rà leakage/rights ra sao?
5. Ai xác nhận GT source timeline và threshold hiện hành, xử lý legacy thiếu event ID hoặc review conflict thế nào?
6. Cadence, drop/reconnect, partial coverage, common exposure, biên event và run provenance nào được chấp nhận cho FAR?
7. Decode profile, near-duplicate thresholds, source/scene attribution, retention, audit log ACL và công bố gì được phép?
8. Ai duyệt shadow rollout và tách quyết định nghiệm thu với quyền thực thi Phase 3?

Chưa thể kết luận danh tính/ủy quyền thật, trust root được duyệt, quyền nguồn video, GT consensus, loader membership, coverage thật hoặc scientific acceptance chỉ từ repository hiện có. Audit không tạo approval, trust root, signer, reviewer, private key hoặc chữ ký, không thay Gate hay GT và không commit/push/merge. [TP-19](TRUST_POLICY_V1_REQUIREMENTS.csv)
