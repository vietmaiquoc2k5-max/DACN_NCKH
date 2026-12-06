# FireWatch — Skill readiness và kiểm tra nền Tuần 8

**Ngày 30/11/2026, Asia/Saigon. Tổng thể PARTIAL.** Phạm vi: xác minh dự án tại `D:\workspace\DACN_NCKH`, lập bộ bàn giao từ bằng chứng có sẵn.

## Git và quy tắc áp dụng

| Ref | SHA xác minh |
|---|---|
| Checkout `fix-4` và GitHub `fix-4` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` |
| GitHub `HEAD → main` | `59ad331b9a47c14cb59d4f1b8736e0c6304eac8b` |
| GitHub `publish/week6-hardening` | `ca22a6723869bf229321d8c7396d2a11086e4cc6` |

Không có `AGENTS.md` hoặc `.codex/` tại root trong lần kiểm tra. Áp dụng chỉ dẫn AGENTS.md ngài cung cấp, đề cương DOCX, `.agents/rules/de_cuong_nckh.md`, `.agents/rules/graphify.md` và `.agents/workflows/graphify.md`. Đã rà danh mục `.agents/skills/`, `.agent/skills/`, `C:/Users/thien/.agents/skills`, `C:/Users/thien/.codex/skills`, cache plugin Codex và các đường dẫn skill Antigravity được kiểm tra. `.agent/skills/` có bản `verification-before-completion` riêng, lượt này dùng bản Superpowers trong catalog. Hai mục `.agents/skills/` và `skills-lock.json` đã untracked từ đầu.

## Skill thực tế

Mức bằng chứng: catalog phiên chứng minh Codex đã phát hiện skill, lời gọi/quy tắc đã áp dụng chứng minh sử dụng trong lượt này. Không có receipt runtime từ Antigravity. Việc cài trước đó cho cả hai agent chỉ chứng minh CLI đã đặt tệp ở vị trí dùng chung.

| Skill | Nguồn / phiên bản / đường dẫn | Bằng chứng và phân công |
|---|---|---|
| Superpowers | Jesse Vincent, `obra/superpowers` 7.0.1, `C:/Users/thien/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1` | Manifest `.codex-plugin/plugin.json` và catalog phiên. Đã áp dụng using-superpowers và verification-before-completion. Brainstorming đã đọc cho phần lập tài liệu. Dùng planning, debug, TDD, review khi tác vụ tương ứng phát sinh. |
| Graphify | `graphifyy 0.9.103` trong `.venv/Lib/site-packages`, skill `.agent/skills/graphify/SKILL.md` | Đã đọc hướng dẫn và chạy CLI trực tiếp từ venv. Có rule/workflow dự án. Chưa xác nhận skill Graphify nằm trong catalog runtime Codex hoặc Antigravity. Dùng để truy vết phụ thuộc. |
| UI UX Pro Max | `.agents/skills/ui-ux-pro-max/SKILL.md`; version/upstream checkout chưa xác minh từ metadata local | Có trong catalog Codex, đọc để xác minh; dành riêng cho dashboard được ủy quyền. Không áp dụng UI skill vào dashboard trong lượt này. |
| constraint-driven-development | Xem nguồn chung bên dưới | Catalog và áp dụng ngưỡng MT1–MT5 theo E01, giữ test assertions hiện hữu. |
| source-driven-development | Như trên | Catalog và đối chiếu nguồn gốc D-Fire, ByteTrack, RT-DETR và template IEEE cho paper. |
| documentation-and-adrs | Như trên | Catalog và áp dụng các mục truy vết nguồn, kiến trúc, tái lập vào tài liệu bàn giao. |
| git-workflow-and-versioning | Như trên | Catalog và đối chiếu remote refs, divergence và phạm vi diff. |
| security-and-hardening | Như trên | Catalog, áp dụng allowlist graph và kiểm soát release, URI/ảnh riêng. |
| performance-optimization | Như trên | Catalog, đánh giá phép đo luồng chậm nhất theo scope lịch sử, chưa có profiling mới. |
| observability-and-instrumentation | Như trên | Catalog, đưa per-stream FPS, p95, queue/drop và reconnect vào tiêu chí staging. |
| shipping-and-launch | Như trên | Catalog, áp dụng manifest, tiêu chí release và rollback trong kế hoạch. |
| code-simplification | Như trên | Catalog, giữ phạm vi thay đổi ở graph và tài liệu, không có refactor cần xác minh. |

Chín skill lấy từ `addyosmani/agent-skills`, commit `e997ac5b9a74eab332d5e9793bb38a38c8cfdd74` trong `skills-lock.json`. Không thấy version riêng trong metadata SKILL.md. Đường dẫn từng skill là `.agents/skills/<tên>/SKILL.md`. Không cài thêm skill. Không thấy mục bắt buộc nào vắng trên đĩa.

## Graphify

Graph gốc ngày 06/11/2026 là đồ thị rộng, state ghi `code_only=false` và manifest có thư mục dataset. `check-update` exit 0 không chứng minh graph khớp HEAD. Graph cũ trả `MultiCameraManager` ở dòng 883; nguồn hiện tại dòng 964. CLI hỗ trợ `update <path>` (AST) nhưng giữ cấu hình scan gia tăng của graph cũ, nên dùng rebuild cục bộ từ snapshot allowlist để tách rõ phạm vi. Chỉ sao 234 tệp Python tracked của src, scripts, baselines, studio GT, tests, toolkit và entrypoint gốc. Không đưa dữ liệu, credential, DB, model, cấu hình camera, ảnh/video hoặc thư mục sinh tự động vào staging.

Bản mới: [graph JSON](../../../graphify-out/week8-code-only-0275afeb/graph.json), [HTML](../../../graphify-out/week8-code-only-0275afeb/graph.html), [report](../../../graphify-out/week8-code-only-0275afeb/GRAPH_REPORT.md), [manifest](../../../graphify-out/week8-code-only-0275afeb/manifest.json) và [allowlist](../../../graphify-out/week8-code-only-0275afeb/source-scope.txt). Đếm 3.379 nút, 9.515 cạnh, 126 cộng đồng; 7 tệp không trích được symbol. Truy vấn bản mới khớp `src/camera_manager.py:964`, `web_app.py:37` và constructor tại `web_app.py:94`. Các suy luận cạnh là gợi ý để đọc mã. Graph gốc giữ tại vị trí cũ; bản mới cần `--graph` khi truy vấn và nằm trong phạm vi Git ignore. CLI hiện tại không sinh `.graphify_build_state.json` cho lần extract/cluster này.

## Lệnh và kết quả

| Lệnh / kiểm tra | Exit | Kết quả |
|---|---:|---|
| `git status -sb`, `git rev-parse HEAD`, `git rev-list --left-right --count <ref>...HEAD` | 0 | PASS cho snapshot local và số divergence. |
| `git ls-remote --symref origin HEAD refs/heads/main refs/heads/fix-4 refs/heads/publish/week6-hardening` | 1 rồi 0 | Lần đầu sandbox không có mạng. Lần đọc trực tiếp được phép đã trả đủ refs. |
| `graphify --help`, `graphify check-update .`, `python -m pip show graphifyy` | 0 | PASS cho CLI và version, không dùng check-update để kết luận freshness. |
| `graphify explain CameraManager` | 4 | Tên chưa chính xác, CLI gợi ý `MultiCameraManager`. |
| `graphify extract . --code-only`, `graphify cluster-only . --no-label` (staging) | 0, 0 | PASS cho tạo graph code-only cục bộ. |
| `graphify explain MultiCameraManager --graph <graph mới>` | 0 | PASS cho đối chiếu nguồn. Lần lọc pipeline bằng `Select-Object -First` trả −1 do cắt output, đã chạy lại với tiêu thụ hết output. |
| `python --version`, `python -m pip check` trong .venv | 0, 0 | PASS cho Python 3.11.9 và consistency của package đã cài. |
| Probe metadata gồm `pytest` | 1 | `PackageNotFoundError: pytest`. Thiếu pytest trong venv này. |

Metadata venv hiện tại ghi torch 2.15.0, Ultralytics 8.4.198 và Streamlit 1.66.1. Đây là môi trường khác bản ghi Tuần 6. Không phát hiện onnxruntime, openvino hay tensorrt tại thời điểm kiểm tra. `pip check` không xác minh độ đủ của runtime export, CUDA, FFprobe hoặc suite test. Không đổi dependencies. Chưa chạy suite nghiên cứu.

Chrome headless in PDF trong sandbox trả −2147483645 và không sinh tệp. Chạy lại với profile riêng và chặn phân giải tên mạng trả 0. Kiểm tra PDF có chữ ký `%PDF-` và đúng 6 đối tượng trang. Đây là bản đọc thử hai cột, chưa xác nhận template của một hội nghị cụ thể.

Xác minh bàn giao bằng `.venv/Scripts/python.exe -X utf8 -` trả 0: 11 tài liệu và liên kết local, PDF 6 trang, 8 slide, manifest đúng 234 tệp Python tracked, 4 SHA-256 nguồn khớp registry, gate false và OP PROVISIONAL, `git diff --exit-code HEAD --` trả 0. Lần chạy trước thiếu chế độ UTF-8, lỗi Windows cp1252 khi đọc JSON. Sửa encoding ở lệnh kiểm tra, không sửa artifact nguồn.

## Xung đột và blocker

- Rule đề cương có dòng lịch sử gọi OP là OFFICIAL, nhưng `runs/benchmarks/week4_final/operating_point.json` và protocol hiện ghi PROVISIONAL. Local gate receipt ghi `BLOCKED`, `phase_3_eligible=false`. Phase 3 không chạy. Kết quả FAR và CI Tuần 4 giữ trong phạm vi lịch sử.
- Báo cáo Tuần 6 chỉ tới raw bundle không hiện diện ở đường dẫn quy định tại checkout này; lưu báo cáo như bằng chứng thứ cấp. Xem registry để truy xuất bundle và xác minh nguồn.
- Chưa có receipt Antigravity, nguồn/version UI UX Pro Max, hoặc Master Prompt V2 trong ngữ cảnh cung cấp. Đã triển khai theo chín đầu ra trong yêu cầu hiện có.
- Còn cần quyết định của người phụ trách về GT/cohort, runtime staging, kênh cảnh báo, nghiệm thu và phát hành. Xem phiếu nghiệm thu.

SHA-256 checkpoint demo `best.pt`: `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`.

## V8 — sử dụng graph lịch sử

Graphify 0.9.103: chạy graphify explain MultiCameraManager --graph <graph code-only 0275afeb> exit 0. Graph trỏ lớp tới camera_manager.py:964, bản V8 lớp nằm ở dòng 1310. Mối liên hệ với SharedFireSmokeDetector đã đối chiếu trực tiếp trong mã. Giữ nguyên graph lịch sử theo phạm vi V8. Superpowers được áp dụng để cô lập worktree, thiết kế thay đổi, tái hiện lỗi trước khi sửa và kiểm chứng sau sửa. Không cài lại skill hay phụ thuộc khoa học.
