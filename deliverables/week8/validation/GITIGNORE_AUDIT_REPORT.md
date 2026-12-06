# Audit Git ignore — W8V4-20261130-7d6cb0ac

Worktree biệt lập D:\workspace\DACN_NCKH_week8_rc, detached HEAD 7d6cb0ac38006d9028e0ce0fdc85c8297f766916. Checkout gốc fix-4 giữ bản sửa .gitignore của ngài (SHA-256 aa7dba6a87bf424f355ecc176cec406ef6f0c7d24c40b74a958a9a411af1beb2). So sánh .gitignore (thêm / xóa / tệp) main → candidate: 132 / 17 / .gitignore; fix-4 → candidate: 13 / 0 / .gitignore.

Dùng git-workflow-and-versioning để pin HEAD và kiểm index; security-and-hardening để tách secrets/runtime; code-simplification để bỏ một rule Graphify trùng tương đương; shipping-and-launch để tách danh sách giữ và công bố. Đã kiểm thư mục skill gốc .agents/skills và .agent/skills, cùng .agents/skills và .codex/skills cấp user. Superpowers trong plugin cache ngoài repo. Skill-lock vẫn trackable. Thư mục .agent đã bị ignore toàn bộ từ trước; quy tắc dự án nằm dưới .agents/rules và .agents/workflows. Chưa có ngoại lệ custom skill được duyệt.

## Thay đổi

Chặn skill bên thứ ba, state agent, venv thử nghiệm, cache Python/Node, runtime DB sidecar, snapshot, secret stores, TeX intermediates và Office lock. Giữ quy tắc uploads, Graphify, Telegram diagnostics và allowlist khoa học đã có. Bỏ **/graphify-out/ vì graphify-out/ vốn đã áp dụng ở mọi cấp. Không đưa wildcard toàn bộ định dạng khoa học. Bảng dưới phân biệt phủ định ! với match ignore khi dùng -v.

## Lệnh và kiểm chứng

- git ls-files -ci --exclude-standard -z (trước/sau, exit 0).
- git status --short --untracked-files=all và git diff -- .gitignore có biên nhận trong lượt thực thi.
- TC10: git diff --name-only, exit 0, chỉ .gitignore tại lần audit ban đầu; hai tệp fixture được sửa sau đó; blob khoa học tracked giữ nguyên.
- TC11: git ls-files --stage -z, exit 0, output trước/sau giống byte; git diff --cached --quiet, exit 0 trước thay đổi. Worktree gốc không đổi .gitignore.
- TC01–09: từng lệnh git check-ignore -v --no-index -- <path> có kết quả sau.

| TC | Path | Exit | Kết quả | Rule |
|---|---|---:|---|---|
| TC01 | .agents/skills/ui-ux-pro-max/SKILL.md | 0 | ignored | .gitignore:215:/.agents/skills/ → .agents/skills/ui-ux-pro-max/SKILL.md |
| TC01 | .agents/skills/code-simplification/SKILL.md | 0 | ignored | .gitignore:215:/.agents/skills/ → .agents/skills/code-simplification/SKILL.md |
| TC01 | .agent/skills/graphify/SKILL.md | 0 | ignored | .gitignore:190:.agent/ → .agent/skills/graphify/SKILL.md |
| TC01 | .codex/skills/superpowers/SKILL.md | 0 | ignored | .gitignore:216:/.codex/skills/ → .codex/skills/superpowers/SKILL.md |
| TC01 | .claude/skills/superpowers/SKILL.md | 0 | ignored | .gitignore:217:/.claude/skills/ → .claude/skills/superpowers/SKILL.md |
| TC01 | .gemini/skills/test/SKILL.md | 0 | ignored | .gitignore:218:/.gemini/skills/ → .gemini/skills/test/SKILL.md |
| TC01 | .cursor/skills/test/SKILL.md | 0 | ignored | .gitignore:219:/.cursor/skills/ → .cursor/skills/test/SKILL.md |
| TC01 | .antigravity/skills/test/SKILL.md | 0 | ignored | .gitignore:220:/.antigravity/skills/ → .antigravity/skills/test/SKILL.md |
| TC02 | graphify-out/graph.json | 0 | ignored | .gitignore:53:graphify-out/ → graphify-out/graph.json |
| TC02 | graphify-out/cache/index.json | 0 | ignored | .gitignore:53:graphify-out/ → graphify-out/cache/index.json |
| TC02 | nested/graphify-out/graph.html | 0 | ignored | .gitignore:53:graphify-out/ → nested/graphify-out/graph.html |
| TC02 | .graphify/cache/index.json | 0 | ignored | .gitignore:54:.graphify/ → .graphify/cache/index.json |
| TC03 | .venv-test/Scripts/python.exe | 0 | ignored | .gitignore:249:.venv-*/ → .venv-test/Scripts/python.exe |
| TC03 | .venv-rc/Scripts/python.exe | 0 | ignored | .gitignore:249:.venv-*/ → .venv-rc/Scripts/python.exe |
| TC03 | .venv/Scripts/python.exe | 0 | ignored | .gitignore:19:.venv/ → .venv/Scripts/python.exe |
| TC03 | temp_pytest/test.tmp | 0 | ignored | .gitignore:6:temp_pytest/ → temp_pytest/test.tmp |
| TC03 | node_modules/demo/index.js | 0 | ignored | .gitignore:257:node_modules/ → node_modules/demo/index.js |
| TC03 | .pytest_cache/v/cache | 0 | ignored | .gitignore:5:.pytest_cache/ → .pytest_cache/v/cache |
| TC04 | alerts.db | 0 | ignored | .gitignore:32:alerts.db → alerts.db |
| TC04 | alerts.db-wal | 0 | ignored | .gitignore:274:*.db-wal → alerts.db-wal |
| TC04 | test.db-shm | 0 | ignored | .gitignore:273:*.db-shm → test.db-shm |
| TC04 | .env | 0 | ignored | .gitignore:170:.env → .env |
| TC04 | .codex/auth.json | 0 | ignored | .gitignore:233:/.codex/auth.json → .codex/auth.json |
| TC04 | .streamlit/secrets.toml | 0 | ignored | .gitignore:284:/.streamlit/secrets.toml → .streamlit/secrets.toml |
| TC04 | credentials/test.json | 0 | ignored | .gitignore:283:/credentials/ → credentials/test.json |
| TC04 | auto.key | 0 | ignored | .gitignore:204:auto.key → auto.key |
| TC04 | uploads/private.mp4 | 0 | ignored | .gitignore:186:/uploads/ → uploads/private.mp4 |
| TC04 | telegram_test_error.txt | 0 | ignored | .gitignore:210:/telegram_test_error.txt → telegram_test_error.txt |
| TC05 | deliverables/week8/IEEE_MANUSCRIPT.aux | 0 | ignored | .gitignore:294:/deliverables/week8/**/*.aux → deliverables/week8/IEEE_MANUSCRIPT.aux |
| TC05 | deliverables/week8/IEEE_MANUSCRIPT.fls | 0 | ignored | .gitignore:299:/deliverables/week8/**/*.fls → deliverables/week8/IEEE_MANUSCRIPT.fls |
| TC05 | deliverables/week8/IEEE_MANUSCRIPT.log | 0 | ignored | .gitignore:306:/deliverables/week8/**/IEEE_MANUSCRIPT.log → deliverables/week8/IEEE_MANUSCRIPT.log |
| TC05 | deliverables/week8/~$defense.pptx | 0 | ignored | .gitignore:310:~$*.pptx → deliverables/week8/~$defense.pptx |
| TC06 | AGENTS.md | 1 | trackable | — |
| TC06 | .agents/rules/graphify.md | 1 | trackable | — |
| TC06 | .agents/workflows/graphify.md | 1 | trackable | — |
| TC06 | skills-lock.json | 1 | trackable | — |
| TC07 | deliverables/week8/IEEE_MANUSCRIPT.tex | 1 | trackable | — |
| TC07 | deliverables/week8/IEEE_MANUSCRIPT.pdf | 1 | trackable | — |
| TC07 | deliverables/week8/DEFENSE.pptx | 1 | trackable | — |
| TC07 | deliverables/week8/validation/regression.log | 1 | trackable | — |
| TC07 | deliverables/week8/RELEASE_FILE_MANIFEST.csv | 1 | trackable | — |
| TC08 | src/camera_manager.py | 1 | trackable | — |
| TC08 | tests/test_week7_api.py | 1 | trackable | — |
| TC08 | Dockerfile | 1 | trackable | — |
| TC08 | requirements-dev.txt | 1 | trackable | — |
| TC08 | .env.example | 0 | trackable | .gitignore:172:!.env.example → .env.example |
| TC08 | .env.template | 0 | trackable | .gitignore:281:!/.env.template → .env.template |
| TC09 | data/ground_truth/events.jsonl | 1 | trackable | — |
| TC09 | data/video_dataset_list.csv | 1 | trackable | — |
| TC09 | best.pt | 1 | trackable | — |
| TC09 | runs/benchmarks/week4_final/operating_point.json | 0 | trackable | .gitignore:105:!/runs/benchmarks/**/operating_point.json → runs/benchmarks/week4_final/operating_point.json |
| TC09 | runs/benchmarks/week4_final/summary.json | 0 | trackable | .gitignore:62:!/runs/benchmarks/**/summary.json → runs/benchmarks/week4_final/summary.json |
| TC09 | runs/benchmarks/week4_acceptance_closure/run_20261114_73034262/vn_pos_gt_events.jsonl | 0 | trackable | .gitignore:143:!/runs/benchmarks/week4_acceptance_closure/run_20261114_73034262/vn_pos_gt_events.jsonl → runs/benchmarks/week4_acceptance_closure/run_20261114_73034262/vn_pos_gt_events.jsonl |

## Tracked nhưng match ignore

Có 3,937 tệp tracked match rule sau sửa, 3,937 đã match baseline, 0 phát sinh, 0 tệp mất match. Ignore không tự untrack.

| Phân loại | Tổng | Mới |
|---|---:|---:|
| SAFE_TO_UNTRACK | 0 | 0 |
| REQUIRES_SCIENTIFIC_REVIEW | 337 | 0 |
| REQUIRES_PUBLICATION_REVIEW | 3153 | 0 |
| SENSITIVE_SECURITY_REVIEW | 4 | 0 |
| MUST_KEEP_TRACKED | 443 | 0 |

Chi tiết ở CSV (chỉ lưu trong RC). [Lệnh dự thảo](PROPOSED_UNTRACK_COMMANDS.md) chỉ liệt kê cache tái tạo và các đường dẫn ưu tiên đã kiểm; không tự tạo lệnh cho toàn bộ dữ liệu nghiên cứu.

## Khoảng trống allowlist có sẵn

- runs/audits/week6/validation_gate_result.json — exit 0; .gitignore:57:/runs/*	runs/audits/week6/validation_gate_result.json.
- runs/benchmarks/week4_final/operating_point_audit.json — exit 0; .gitignore:59:/runs/benchmarks/**	runs/benchmarks/week4_final/operating_point_audit.json.
- runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_gate_readonly_snapshot.json — exit 0; .gitignore:59:/runs/benchmarks/**	runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_gate_readonly_snapshot.json.
- runs/benchmarks/week7/rtsp_metrics_20261113_233833_fbb73839/camera_metrics.json — exit 0; .gitignore:59:/runs/benchmarks/**	runs/benchmarks/week7/rtsp_metrics_20261113_233833_fbb73839/camera_metrics.json.

Gate và raw provenance đã lưu trong workspace/kho nội bộ hạn chế theo registry. Bằng chứng chưa qua duyệt không được mở allowlist công khai tự động. Với các metrics/biên nhận cần phát hành, yêu cầu chủ dữ liệu duyệt bản tổng hợp đã khử nhạy cảm và ngoại lệ đúng tên tệp. Các tệp đã tracked vẫn giữ nguyên ngay cả khi rule baseline match.

Final worktree branch: week8/rc-7d6cb0ac. git status --short --untracked-files=all, git ls-files -ci --exclude-standard, git diff -- .gitignore, git diff --check và git diff --cached --exit-code đều exit 0. .gitignore +101/-1. Hai tệp test fixture đổi riêng. Sau regression đối chiếu lại tracked diff, tài liệu benchmark được phục hồi từ đúng blob HEAD và các hiện vật khoa học tracked giữ nguyên. Xem chính sách kho hạn chế tại docs/ARTIFACT_RETENTION_POLICY.md khi phân loại raw evidence.

## V5 — kiểm tra lại trên commit RC

V5 chạy lại 53 đường dẫn TC01–TC09 bằng git check-ignore -v --no-index, tất cả khớp. Index giữ nguyên, 3.937 tracked khớp ignore như V4. Gate receipt và benchmark audit vẫn theo chính sách kho hạn chế đã nêu. .gitignore không cần sửa thêm.

## V8 — kiểm lại trên main tích hợp

Đã chạy 58/58 kiểm tra đúng kỳ vọng bằng git check-ignore -v --no-index. Trong lượt đầu, regression.log là probe duy nhất bị bỏ qua. Đã khôi phục allowlist đúng tệp bằng phủ định, dành riêng cho log đã làm sạch. Tệp log runtime khác vẫn dùng staging. Bản ghi lệnh, rule và exit code nằm trong runs/benchmarks/week8_v8/gitignore_receipt.json. Các lệnh git ls-files -ci --exclude-standard -z, git status --short --untracked-files=all, git diff -- .gitignore và git diff --cached --quiet đều exit 0. Có 3.937 đường dẫn tracked khớp ignore, gồm cả các mục giữ chính sách khoa học; 6/6 hiện vật V6 vẫn nằm trong index. Đối chiếu snapshot chỉ chứa Git ignore tại HEAD không thấy tệp tracked nào mới khớp ignore. Bảng review có 0 mục an toàn gỡ, 2 mục khoa học, 2 mục quyền công bố, 2 mục nhạy cảm và 3 mục cần giữ tracked. [Bảng phân loại](TRACKED_ARTIFACT_REVIEW.csv). Việc công bố hay gỡ theo dõi chờ duyệt.
