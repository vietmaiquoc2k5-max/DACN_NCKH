# FireWatch Week 6 · Blocker Execution V2

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


**Week 6 PARTIAL. Scientific Gate BLOCKED. Phase 3 ineligible.**

- **Git** · \`fix/week6-eof-auditor-closure-20261208\` tại \`5b81e5e244073f3498a61597c026334592a005cf\`. Báo cáo mới lưu local theo chỉ thị V2 về Git.
- **Đã chạy** · Rehash 20 payload trước, kiểm video và frame/weights, Gate CLI, targeted pytest, hai FFprobe native PTS, D-Fire exact/dHash và source/scene lookup, runtime initialization và parity ba backend. \`command_receipts.json\` và \`evidence_index.json\` ghi argv, exit code và SHA.
- **Đọc và đối chiếu** · Hai form V6, strict negative receipt \`20261210_133912\`, protocol, MT2 config/metric CSV, pilot MT4, benchmark V6 và GitHub Actions đúng HEAD. Full decode negative và benchmark hiệu năng dùng chứng cứ đã ghim.
- **Hồi quy** · 246 passed, 11 skipped, exit 0. GitHub Actions run 48499467205 success. Gate CLI exit 0 và verdict BLOCKED.
- **Đã làm rõ** · Phân nhóm 46/14, xác định ba offset vượt video, đối chiếu 13 EOF và recheck 5 checkpoint MT2, tái hiện D-Fire overlap, xác minh freeze/replay pilot và parity. Các điều kiện nghiệm thu khoa học vẫn đang chờ.

| Mục | Trạng thái | Bằng chứng chính |
| --- | --- | --- |
| MT1 | BLOCKED | 46 hồ sơ sẵn sàng, 14 HOLD; 0/60 người duyệt xác minh. |
| MT2 | PARTIAL / NOT_VERIFIED | Hai variant có checkpoint vật lý, thiếu receipt huấn luyện, split/scene và B1/B2. |
| MT3 | BLOCKED / NOT_RUN | 0/5 positives, 0/13 negatives, 0/18.000 giây. FAR NOT_ESTIMABLE. |
| MT4 | Pilot FAIL; acceptance NOT_RUN | Replay +1,58 điểm % VN, −3,05 điểm % D-Fire. Pilot validation một seed. |
| MT5 | PARTIAL | Ba backend parity; OpenVINO GPU/TensorRT BLOCKED_ENVIRONMENT. Bốn luồng file chưa đạt; RTSP NOT_RUN. |

\`USER_ACTION_REQUIRED.md\` giao việc cho người sở hữu annotation, reviewer, dữ liệu và môi trường. \`SHA256SUMS.txt\` liệt kê toàn bộ payload mới và SHA-256. Mọi bằng chứng hiện tại vẫn chưa đủ để tuyên bố hoàn thành Tuần 6.
