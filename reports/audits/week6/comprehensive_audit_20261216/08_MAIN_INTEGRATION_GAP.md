# Main integration

`origin/main` `cdb403f8a04036c33702c6ac0b8f73de0d707e0b`. Đối chiếu tổ tiên, blob IDs và patch equivalence. Ahead/behind lấy theo `origin/main...ref`. Scope artifact trong bảng giới hạn ở các đường deliverables Tuần 6, Recovery V1/V5/V6 và nhóm module đối chiếu. Patch khác nhau không đủ để kết luận khác logic toàn bộ. https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/cdb403f8a04036c33702c6ac0b8f73de0d707e0b...d31cd09d6c241950742b2a9e9d23910af944ac79

| Ref | Commit rút gọn | Ahead/behind | Commit riêng chưa có patch tương đương | Đích scope vắng main | Ví dụ đích |
|---|---|---|---:|---:|---|
| audit/week6-human-review-20261206, origin/audit/week6-human-review-20261206 | `e1a48f2a4e7c` | 0/29 | 0 | 0 | Không có trong scope lọc |
| backup/week6-before-large-file-recovery-20261129 | `1589253bf86f` | 5/89 | 5 | 0 | Không có trong scope lọc |
| fix-4 | `ac2ad282caa8` | 9/88 | 7 | 2 | `scripts/build_week6_failure_catalog.py` · `scripts/week6/synthetic_event_ablation.py` |
| fix/week6-eof-auditor-closure-20261208, origin/fix/week6-eof-auditor-closure-20261208 | `639eb06a7e25` | 38/21 | 38 | 14 | `deliverables/week6/WEEK6_CLOSURE_V5.md` · `deliverables/week6/WEEK6_CLOSURE_V6.md` · `deliverables/week6/failure_catalog_validation_20261208.json` |
| hardening/week6-p1-fail-closed, recovery/week6-clean-20261129, release/week6-complete-selective | `0275afeb5456` | 0/88 | 0 | 0 | Không có trong scope lọc |
| main | `2f768050edb8` | 0/110 | 0 | 0 | Không có trong scope lọc |
| publish/week6-hardening, origin/publish/week6-hardening | `7d6cb0ac3800` | 0/63 | 0 | 0 | Không có trong scope lọc |
| release/week6-engineering-selective, origin/release/week6-engineering-selective | `dd46fc22fbbc` | 0/87 | 0 | 0 | Không có trong scope lọc |
| swarm-inference-op-139c783e | `c95907f6b8cf` | 0/137 | 0 | 0 | Không có trong scope lọc |
| sync/fix4-all-files-20261207, origin/sync/fix4-all-files-20261207 | `60d6304b13be` | 8/21 | 8 | 2 | `scripts/build_week6_failure_catalog.py` · `scripts/week6/synthetic_event_ablation.py` |
| week6/technical-closure-20261208, origin/week6/technical-closure-20261208 | `d31cd09d6c24` | 89/21 | 89 | 232 | `deliverables/week6/failure_catalog_validation_20261208.json` · `deliverables/week6/mt2_standardized_eval_20261208.json` · `deliverables/week6/week6_export_parity_receipt_20261208.json` |
| origin/HEAD, origin/main | `cdb403f8a040` | 0/0 | 0 | 0 | Không có trong scope lọc |
| origin/optimization/firewatch-v2 | `3a7241d62fda` | 18/8 | 18 | 0 | Không có trong scope lọc |

Main là descendant của các head selective release, hardening/publish và human-review package nêu trong CSV. Backup 20261129, fix-4, EOF closure, sync, technical closure và optimization còn commit riêng. Fix-4 có hai cặp patch tương đương với origin/main, cặp human review `13ae2abc`/ `e1a48f2a` và cohort/input checks `ebf22804`/ `1d9807b2`. Ancestry của các nhánh đã tích hợp không đảm bảo mọi file tại tip cũ còn nguyên ở main.

| Module hoặc artifact | Source | Có trên main và tương đương | Rủi ro và hướng xử lý |
|---|---|---|---|
| `.github/workflows/ci.yml` | Tuần 6 `d31cd09d6c24` | Có, blob khác (e77580d1bcce / bc1f4aabb295) | Review diff và contract trước khi chọn patch. |
| `scripts/validate_week6_gate.py` | Tuần 6 `d31cd09d6c24` | Có, blob khác (a0ab6f991d80 / 5717d00be39c) | Review diff và contract trước khi chọn patch. |
| `scripts/run_week6_ablation.py` | Tuần 6 `d31cd09d6c24` | Có, blob khác (30b0222c2f55 / 57eb5ea8f891) | Review diff và contract trước khi chọn patch. |
| `src/video_audit_v2.py` | Tuần 6 `d31cd09d6c24` | Có, blob khác (a0fda14bcd80 / fa5e264c7f2e) | Review diff và contract trước khi chọn patch. |
| `scripts/week6/collect_local_closure_evidence.py` | Tuần 6 `d31cd09d6c24` | Vắng | Review diff và contract trước khi chọn patch. |
| `src/event_eval.py` | Tuần 6 `d31cd09d6c24` | Cùng blob f6d95e8f6ba6 | Không cần tích hợp bản này. |
| `scripts/run_week4_complete_validation.py` | Tuần 6 `d31cd09d6c24` | Cùng blob 3e50bc08d8ad | Không cần tích hợp bản này. |
| `src/camera_manager.py` | Tuần 6 `d31cd09d6c24` | Có, blob khác (0877666c7519 / ef8dd610c114) | Review diff và contract trước khi chọn patch. |
| `ground_truth_studio/review_repository.py` | Tuần 6 `d31cd09d6c24` | Cùng blob af122f53954a | Không cần tích hợp bản này. |
| G2/P2, trust/review package, receipt archive | Tuần 6 `d31cd09d6c24` | Một số đích vắng ở main | Giữ archive và source SHA. Không ghi đè Gate receipt hiện hữu bằng bản lịch sử. |
| M0 và MT2 raw receipts | Tuần 6; EOF closure có bản report/deliverable riêng | Main thiếu các deliverable đối chiếu | Chọn evidence nhỏ và bind nguồn, không lấy số report làm kết quả mới. |
| Cohort B+ optimization và camera | Optimization `3a7241d62fda82d15134a04feb5ef69c6f4c62b5` | Branch còn 18 commit riêng | Bảo toàn runtime CameraManager mới hơn của main trước khi tích hợp từng hunk. Preflight không cấp quyền train. |

Candidate review riêng: `5ad20f2ed52d78cac3be1fd2693bc970a409d39d` (Gate/review packaging), `3e32771a9ba6e67ecad979f1c3c8ece0cc197432` (EOF collector), `c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364` (CI 123 follow-up). Tránh merge toàn nhánh lịch sử chứa writer GT, manifest, OP hoặc dữ liệu lớn. Review API/UI/SQLite/camera/Telegram ở lượt tích hợp sau. Chưa kiểm tương đương ngữ nghĩa mọi file và chưa thực hiện merge.

## Commit riêng theo patch comparison

### 1589253bf86f789b255983b0ab4a8a6a13eaede2

- 1589253bf86f789b255983b0ab4a8a6a13eaede2 feat: add cohort 12 ffmpeg audit reports, benchmarks, and validation tests
- cbb0ad362633f6fb0c117695a9a9d3458e8487de feat: add camera manager, automated test audit reports, and validation documentation
- 73c60ce6d65483cfa9e9713af118c1aac2cee49b docs: add second review audit, completion, and handoff reports for VN_NEG_45
- 93cecfe6be7488ce52485a6904eea47a8024de54 docs: add full reaudit and human review documentation for validation videos
- 49e62b2e95f5e3740f44ca107b655aa66d8413f2 add validation negative video dataset and review worksheet

### ac2ad282caa8b79a755cd6994070ce93821b2e95

- ac2ad282caa8b79a755cd6994070ce93821b2e95 chore(fix-4): commit all 121 pending project files, audits, scripts, and tests
- 81ba629b061edc80d3743960b33fd9386a4ff9f8 Merge branch 'fix-4' of https://github.com/vietmaiquoc2k5-max/DACN_NCKH into fix-4
- 1589253bf86f789b255983b0ab4a8a6a13eaede2 feat: add cohort 12 ffmpeg audit reports, benchmarks, and validation tests
- cbb0ad362633f6fb0c117695a9a9d3458e8487de feat: add camera manager, automated test audit reports, and validation documentation
- 73c60ce6d65483cfa9e9713af118c1aac2cee49b docs: add second review audit, completion, and handoff reports for VN_NEG_45
- 93cecfe6be7488ce52485a6904eea47a8024de54 docs: add full reaudit and human review documentation for validation videos
- 49e62b2e95f5e3740f44ca107b655aa66d8413f2 add validation negative video dataset and review worksheet

### 639eb06a7e251ec6e1be937b66222d2b7e055e9a

- 639eb06a7e251ec6e1be937b66222d2b7e055e9a docs(audit): publish Week 6 final independent audit and verdict package
- 1ded2028640750f20ece560c75c38929c622b0ff audit(week6): publish P0 human-review and P1 engineering closure package
- 634563bfda03fab08ad61f78ff5e038177b9d67f audit(week6): publish post-forensic blocker closure review
- d881c6b669b4c8ac48fb6ef4521076289007fab7 audit(week6): publish video forensic acceptance evidence
- a127fd78d11a8ebecdbe93ede7f39e926a0c77a9 audit(week6): publish human review forensic evidence
- ae30901aee51a49804f4d4c9a61a4af4266a89c4 audit(week6): publish blocker execution v2 evidence
- 5b81e5e244073f3498a61597c026334592a005cf audit(week6): publish final blocker closure evidence
- 6e13ea0b16e7ef8944ec0d5448d33b1d0083ab78 audit(week6): publish evidence rerun summary
- 6ab44b4e016bd85118e29b06b55d3aa36c8a7b29 audit(week6): publish shareable file-discovery worksheets
- 12d43a0cc5ea8f7a6c096374d3d0ba9966833daa audit(week6): inventory human review and scientific gate source files
- dba26bed73d5a4cd9a1b26149631cb4d420c75f2 week6: separate private catalog checks and publish V6 evidence
- eb813a6c86bd326f4415dc3703f1860d1c3eadc3 week6: publish V5 closure evidence and portable gate tests
- 68ed5b9d28f9b27965a2b5f5d3651b760f505e3c week6: harden EOF and record reproducible runtime evidence
- f6cfc89379e87f13d34c4857f0e4129bc3d80908 fix(week6): harden webcam capture and preserve manifest checksums
- 77917df5c41b0d5f5eb3403746ab8e038d9b4eab docs(audit): refresh Week 6 branch and CI verification
- d90d92fec2cfcadb9ff3f1799762d3f32148abe1 docs(audit): record Week 6 full decode closure evidence
- 3fb01797c9b8aff531fe871155ca8fba06090803 docs(audit): record FireWatch Week 6 V4 blocker status
- 43492525a849d37f2e32014cc3b4796532b88e47 fix(week6): harden video EOF and decode integrity audit
- a852bcc15b9cb60c10395612632583601d239816 docs(audit): commit Week 6 P0 blocker verification deliverables (2026-12-08)
- 0651856ef013695612ed80ccbbae53be8c14f00f docs(audit): commit Week 6 final blocker closure V2 audit evidence (EOF validation, fMP4 forensics, gate & regression)
- e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d docs(audit): commit video inventory/metadata and fMP4 integrity forensic audit (VN_NEG_10/48, VN_POS_28)
- b5cb5e3d9091668e70c5fb3692fe8e31091faabc docs(audit): add Week 6 strict read-only scientific audit and per-video blocker report (2026-12-08)
- 2d277c30f2ada586b138ce163ce94123f956f949 docs(week6): add final Week 6 technical closure and scientific acceptance report
- 87f8db3033fd8ccacb6863edff3107c82ce554ab docs(week6): add clean-SHA full pytest regression audit receipt (110/110 targeted, 1030/1041 broad)
- ed2acb5f14935511f0f4db0a6da7caf0979d067b fix(camera): release unopened VideoCapture handles and restrict POSIX backends to CAP_ANY
- 3012dee641e690bf6e1709bd45af01fbc7bc3160 fix(regression): support legacy lock fallback in acquire_inference_slot and guard optional fastapi tests
- 55604b3cf0b4c816287c474e533b05f00420f02c feat(week6): add fresh ONNX/OpenVINO export parity and 1/2/4-cam benchmark receipts
- 559412965dc98e6134c652fa1e514e6e21c15598 feat(week6): add standardized MT2 D-Fire test evaluation and raw receipt
- ec6656eb4ef029188ae33c481a21aa94cbec41cd feat(week6): add fail-closed M0 failure catalog validator, tests, and audit receipt
- de755fcc91f787928527046e32e2236d1f271ac8 test(gate): add fail-closed regression checks for reviewer, SHA, split, EOF, timestamp, and zero-exposure FAR
- 60d6304b13be17b339a5832faee59c09f7e31924 docs(audit): add Week 6 full gap audit and execution roadmap (2026-12-08)
- 0e7d53e4f99f5019a24c56219c45d1c7e9bca68f docs(audit): add Week 6 full completion audit and read-only action checklists (2026-12-08)
- 4e57f04a26c0106ce7f604a556e0dee650533f60 docs(audit): add Week 6 blocker closure audit, critical path, and risk register (2026-12-07)
- 6666364b7c8ea7970ebe0f49a344054d9aeb64f7 docs(audit): add comprehensive Week 6 audit and recovery report (2026-12-07)
- 0db764364ffb8fc166761320e44e2a8321d57c8a docs(audit): add Anti Agent Master Audit and Week 6 task breakdown (2026-12-07)
- 5d9010b05ea13a1c78676d047cf3769b98010e0b docs(audit): add Week 6 audit and P0/P1/P2 execution plan (2026-12-07)
- bf51f2c6215447baa9b3e9416cab735a10d9ec75 docs(audit): add independent read-only Week 6 acceptance audit report (2026-12-07)
- e44d85e46a36de2374e3b872f5c54e8142ded856 chore(sync): publish 114 non-conflicting project files, audits, scripts, and tests from fix-4

### 60d6304b13be17b339a5832faee59c09f7e31924

- 60d6304b13be17b339a5832faee59c09f7e31924 docs(audit): add Week 6 full gap audit and execution roadmap (2026-12-08)
- 0e7d53e4f99f5019a24c56219c45d1c7e9bca68f docs(audit): add Week 6 full completion audit and read-only action checklists (2026-12-08)
- 4e57f04a26c0106ce7f604a556e0dee650533f60 docs(audit): add Week 6 blocker closure audit, critical path, and risk register (2026-12-07)
- 6666364b7c8ea7970ebe0f49a344054d9aeb64f7 docs(audit): add comprehensive Week 6 audit and recovery report (2026-12-07)
- 0db764364ffb8fc166761320e44e2a8321d57c8a docs(audit): add Anti Agent Master Audit and Week 6 task breakdown (2026-12-07)
- 5d9010b05ea13a1c78676d047cf3769b98010e0b docs(audit): add Week 6 audit and P0/P1/P2 execution plan (2026-12-07)
- bf51f2c6215447baa9b3e9416cab735a10d9ec75 docs(audit): add independent read-only Week 6 acceptance audit report (2026-12-07)
- e44d85e46a36de2374e3b872f5c54e8142ded856 chore(sync): publish 114 non-conflicting project files, audits, scripts, and tests from fix-4

### d31cd09d6c241950742b2a9e9d23910af944ac79

- d31cd09d6c241950742b2a9e9d23910af944ac79 docs(week6): publish G2/P2 V3 audit evidence [skip ci]
- bb21588338f5e9b1de4e0021afdfa75bd3e9faec docs(week6): record F01-F12 commit audit [skip ci]
- 30671118b6e86a427f4d82cee8f239ecc2fe3b8d docs(week6): finalize approved root security audit [skip ci]
- a50028b1f7e1ec08dc5f0d103ffb6a118254aab5 docs(week6): record approved media root security review
- c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364 fix(week6): resolve CI 123 media verification regressions
- e3c72f72dbc5347bc789cca8e3f80099751637c9 fix(week6): preserve media errors and exercise G2/P2 in CI
- 2e28aa0d51efad86e67f7d630b26fcf035f5df25 docs(week6): record G2/P2 blocker closure audit
- 3e32771a9ba6e67ecad979f1c3c8ece0cc197432 fix(week6): enforce strict EOF evidence in closure collector
- 5ad20f2ed52d78cac3be1fd2693bc970a409d39d Harden Week 6 Gate, EOF evidence and review packaging
- ff724d718c1f6a1cef036cc4ecefab9c5fdfa5da Document Week 6 Gate Validator P1 and CI 117 audit
- f640f14f59008af7a1e5aeebe62465446169f43a Document Week 6 decode consistency and CI 116 audit
- 57757effd164963998273976d7d035c03941fa73 Document Week 6 P0 human review assignments v3
- 8fc5829e6318531482175616f3cc488654838bdb Add Week 6 P0 human review evidence handoff
- 9a271eb177e58577a73e88694f8c99626f324aea fix(week6): keep Phase 3 locked and capture closure evidence
- 1a870485d7684b3f739aad3ba1d15c40340f9624 docs(week6): record detailed scientific blocker audit
- 1e353dfa88bbe4566da4c144249262eba45afb2a docs(week6): record final scientific evidence inventory
- 86a942615e23af5b71ea3849673638c48249afcc fix(week6): harden review workflows and record regression evidence
- 764d15f07d174922b69c0a11d029f5042c94b284 docs(week6): record blocker resolution forensic audit
- 6977743c2ffcc64c8297991f3d36452a32b4e0d4 docs(week6): record M0 human review and GT blocker audit
- 7e635278ab131763e51724e138c1f008fc6c05e1 docs(week6): record ERR_006 negative label audit
- 11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d docs(week6): record M0 evidence recovery audit
- 77a957b3909949d96f12b0cd278702ecb8ac959f docs(week6): record full M0 priority 3 audit
- eb007995e2969b30cf6934acae107435f0e0fdf6 docs(week6): record pre-priority-3 validation gate recheck
- 30549b926fc9498f7c95509ef5b4ec2f3e652b13 docs(week6): record POS_18 smoke annotation confirmation blocker
- c26c7f235ead55a6223755b43e8faae951c8bb98 docs(week6): verify POS_18 saved draft receipt and source hashes
- 2c5945f33dd864a7a2352c2c603a4dec88faa4db docs(week6): verify POS_17 saved draft receipt and source hashes
- 943cd16ed4441ad1f562fe0a9d984be421d2d53e docs(week6): add POS_17 provenance and receipt findings
- bc9648c342d8c9be4799b4f7a03c8944134ae944 docs(week6): record POS_17 positive review draft audit
- 02c03694da78c048e9d53bef0a7128f8e8ab3c75 docs(week6): add POS_08 cross-branch verification findings
- ee1c75462446c46f6cbcb669f6dc2f1da9c8f951 docs(week6): record POS_08 positive review draft audit
- 9ebf370b2c84406dd75a7e21ab6ed34a9bd459d6 docs(week6): record VN_POS_07 source and positive review audit
- 3cdb855452a8381a371919ac913dd0dccba653df docs(week6): add VN_NEG_47 draft re-verification findings
- a0da37a937a9f660e6faf4f85f05e46103db3dbc docs(week6): record VN_NEG_47 draft evidence audit
- bba153b1cc4038a2d13dca59222e0ec3171a0cfb docs(week6): record VN_NEG_52 draft verification audit
- d7012c2b7bb616ae58d52fc64a5ad9f51f4ea1f0 docs(week6): add VN_NEG_51 evidence closure findings
- 479ea966e7e7f24c1bfbbd00e4e109caa8ca15e2 docs(week6): record VN_NEG_51 draft evidence audit
- 553941e008e2d78a64206da0ef90e6c472086d28 docs(week6): verify VN_NEG_50 saved draft
- cc38fb4ac69138c3d0e13d08abb249c84127bac4 docs(week6): record VN_NEG_49 human review and Gate audit
- d612873e92cbe02430045cc76a31e189f190e33f docs(week6): record VN_NEG Git inventory audit
- fca996d895b20d3ee07c1b77b73e8f66ec54e8ea docs(week6): add VN_NEG_45 annotation handoff
- a3735ec34078153bfd64f2b10e8937732c97213f docs(week6): verify VN_NEG_45 evidence on remote baseline
- 3a5e916ca62ad23f16be7ef9fb00ec64b148db4f docs(week6): reverify VN_NEG_45 draft revision 7
- 16150f40e563f7bd65b326a7c571370cd273220b docs(week6): verify VN_NEG_45 draft and Gate evidence
- fe83524d1961b19eeffa2ff6e0c42b89ce255838 docs(week6): verify local VN_NEG_44 draft revision
- 86dca0cf9942291bc3dbe97354604f93421d502f docs(week6): verify VN_NEG_44 commit provenance
- 81d9c7245d99ae469e705c4c86a4f2130df34570 docs(week6): record VN_NEG_44 draft and Gate evidence
- 19d5473e5be26d22e38949511732000887d477f1 docs(week6): record VN_NEG_43 review and Gate evidence
- 3b4fbb12432de1a433033a2a0d81615e593e31c0 docs(week6): record VN_NEG_42 review and Gate evidence
- a9eced62b421d309ecdb9edb99e8aa8e769c4d99 docs(week6): trace VN_NEG_03 to Validation Gate
- 789127015f457e2e52b98e64284652d866a33594 docs(week6): record VN_NEG_03 revision integrity evidence
- e9fc8233c10ed1ac2d25efbf3d31ad9661692928 docs(week6): record Studio post-fix test evidence
- 070ec028d3df117430b82b1e6bd6a73777a47378 fix(week6): restore missing Studio review payload
- 503b1efc328d1630abc2e4edbe6e755d4e78ad9b docs(week6): record Studio session state blocker audit
- f7fa109a7c8d17831bf2f2a674594b41d45f5af7 docs(week6): document Studio readiness blocker and acceptance order
- 405f2dde74b63c1dad984e333e760e6f2f4437fb docs(week6): record full ground truth audit results
- ee5bcd3f275a07209e9f565219e55e4482a70cd0 docs(week6): publish Ground Truth Studio & 241-video evaluation recovery V1 package
- b20872ef840af780098cb5658d22fabf24fc4fc2 feat(week6): verify ORT CUDA EP parity, optimize 4-stream CPU benchmark, and record V6 evidence
- ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99 fix(week6): correct async benchmark accounting and record V5 evidence
- 37fc9b38d6c05f6a2b948192380e1aa8d7fc1f2c feat(week6): add async bounded-queue b4 benchmark and publish V4 closure package
- a65b343af9a7a49b19f704722a5311d8784461c3 docs(week6): record green GitHub Actions run 48692018959 in V3 closure reports
- 3960ab8dec21e42840441b1b288efe240c6a62e9 fix(week6): isolate gate fail-closed test media fixtures from host dataset
- 752be9127a9f18a86a27619b7bd65e1d121d68fb fix(week6): use passthrough null decode and offset-safe frame count for CI Step 9
- e21ec5e9226fd5b672ac68fa8926975c69f924e7 fix(week6): ensure FFmpeg 6.x EOF parity and update V3 audit evidence
- 34da117c345c5a964571b5e8ff46acd22aef9464 fix(week6): pin nt os.name in black-frame webcam test and add b4 parity benchmark
- 6106ca68167c6cefff0ed1057cfe76da22f40d1d fix(week6): harden EOF auditor, CI parity guards, and technical closure evidence
- 70a2e95061e698d8353ce966ba4d4173efcc0aad docs(audit): publish Week 6 independent evaluation and stop-condition package
- 3c22e125d2786d1590feb8918c1c9d0e1740ff29 docs(audit): publish Week 6 closure audit V4
- 2f1cd2c2923787c698cc1a64461ef91308535200 docs(audit): publish Week 6 acceptance and evidence audit
- 6780fa43136669a616ae31713473504982d68789 docs(audit): publish Full Decode report on Week 6 closure branch
- a852bcc15b9cb60c10395612632583601d239816 docs(audit): commit Week 6 P0 blocker verification deliverables (2026-12-08)
- 0651856ef013695612ed80ccbbae53be8c14f00f docs(audit): commit Week 6 final blocker closure V2 audit evidence (EOF validation, fMP4 forensics, gate & regression)
- e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d docs(audit): commit video inventory/metadata and fMP4 integrity forensic audit (VN_NEG_10/48, VN_POS_28)
- b5cb5e3d9091668e70c5fb3692fe8e31091faabc docs(audit): add Week 6 strict read-only scientific audit and per-video blocker report (2026-12-08)
- 2d277c30f2ada586b138ce163ce94123f956f949 docs(week6): add final Week 6 technical closure and scientific acceptance report
- 87f8db3033fd8ccacb6863edff3107c82ce554ab docs(week6): add clean-SHA full pytest regression audit receipt (110/110 targeted, 1030/1041 broad)
- ed2acb5f14935511f0f4db0a6da7caf0979d067b fix(camera): release unopened VideoCapture handles and restrict POSIX backends to CAP_ANY
- 3012dee641e690bf6e1709bd45af01fbc7bc3160 fix(regression): support legacy lock fallback in acquire_inference_slot and guard optional fastapi tests
- 55604b3cf0b4c816287c474e533b05f00420f02c feat(week6): add fresh ONNX/OpenVINO export parity and 1/2/4-cam benchmark receipts
- 559412965dc98e6134c652fa1e514e6e21c15598 feat(week6): add standardized MT2 D-Fire test evaluation and raw receipt
- ec6656eb4ef029188ae33c481a21aa94cbec41cd feat(week6): add fail-closed M0 failure catalog validator, tests, and audit receipt
- de755fcc91f787928527046e32e2236d1f271ac8 test(gate): add fail-closed regression checks for reviewer, SHA, split, EOF, timestamp, and zero-exposure FAR
- 60d6304b13be17b339a5832faee59c09f7e31924 docs(audit): add Week 6 full gap audit and execution roadmap (2026-12-08)
- 0e7d53e4f99f5019a24c56219c45d1c7e9bca68f docs(audit): add Week 6 full completion audit and read-only action checklists (2026-12-08)
- 4e57f04a26c0106ce7f604a556e0dee650533f60 docs(audit): add Week 6 blocker closure audit, critical path, and risk register (2026-12-07)
- 6666364b7c8ea7970ebe0f49a344054d9aeb64f7 docs(audit): add comprehensive Week 6 audit and recovery report (2026-12-07)
- 0db764364ffb8fc166761320e44e2a8321d57c8a docs(audit): add Anti Agent Master Audit and Week 6 task breakdown (2026-12-07)
- 5d9010b05ea13a1c78676d047cf3769b98010e0b docs(audit): add Week 6 audit and P0/P1/P2 execution plan (2026-12-07)
- bf51f2c6215447baa9b3e9416cab735a10d9ec75 docs(audit): add independent read-only Week 6 acceptance audit report (2026-12-07)
- e44d85e46a36de2374e3b872f5c54e8142ded856 chore(sync): publish 114 non-conflicting project files, audits, scripts, and tests from fix-4

### 3a7241d62fda82d15134a04feb5ef69c6f4c62b5

- 3a7241d62fda82d15134a04feb5ef69c6f4c62b5 docs(training): record Cohort B+ official preflight PASS (READY_AWAITING_APPROVAL)
- 78c4c364eba9a70875361a6edc8ace8cd7fac28b chore(training): lock Cohort B+ manifest and config for official preflight
- 2f9a90ef7ad7d41480d201cd7d04fdd7cde638bd docs(training): prepare Option B proposed cohort manifest and final dataset readiness
- 2938ba1a790cd396c14768165defae556a407c63 docs(training): link V1.4 cohort options and regression in receipt
- a85ba56f9eb96442b8904fb1f4b8f269fd6e48ef docs(training): add V1.4 cohort resolution options A/B and mock execution evidence
- 5c4244035dad3356ccea73250725b3a7e53db283 chore(training): add mock execution pipeline contract and V1.4 tests
- aecdd265774720efa0b2e7aad42e8ef9439108a6 docs(training): record V1.3 frozen-source evidence and near-dup cluster summary
- a613cad5d024bd7ae4b02fe2689cdd26de021a32 chore(training): fail-closed missing manifest in drift guard and mock in dry-run tests
- 7a8577fff873f75c7ed48f173aa4fe2f1123f4e9 chore(training): freeze V1.3 source for near-dup clustering, working copy, and drift guard
- b33072b16ddd3960e6115977ce085d53a00c13fa chore(training): finalize V1.2 readiness, working-copy isolation, LSH screening, and full guard
- e930c5100546293d1c0e7b7d5ff35bd2990710f0 chore(training): close V1.1 readiness blockers, test manifest, env lock, and forensic audit
- 48baf5239b94b93232b557953f1630639e09ee74 chore(training): harden D-Fire preflight, parent provenance, and execution guard (V1.0)
- 1c80687ec22a41f5c0b4559f9b912b202341e780 feat: add human data review tool, store, tests, and Streamlit app for FireWatch audit
- 17ac01c20cb904259cfc9c50e63b6e5d02f22dba chore(data,train): finalize 39-case human review audit and run D-Fire baseline CUDA pilot
- 33177072a1be8af5454ab923e1e8413c804f199b feat(review): add local human data review tool, dual-reviewer isolation, adjudication, and data rights register
- 9aa21e6e69891b080f1b75a904f16151a737476f Fix Linux CI and bound FireWatch profiler and track state
- 9ea5d176487407cd240d450b3122a12a1c6f8d52 docs: record final FireWatch soak evidence and training protocol
- dacac7ae4e148476d5ceae740409e94430cb9521 fix: qualify soak startup and sample GPU memory and utilization
