# Test hồi quy và CI

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


| Kiểm tra | Exit / kết quả |
| --- | --- |
| 8 test module Gate, catalog, manifest, ablation guard và export/runtime | Exit 0 · 246 passed, 11 skipped in 53.77s. |
| Gate CLI thực tế | Exit 0 · verdict BLOCKED và Phase 3 ineligible. |
| GitHub Actions run [48499467205](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48499467205) | HTTP GET exit 0 · workflow và các bước test success trên đúng HEAD. API jobs không trả numeric exit code từng bước. Lần mở job log trực tiếp exit 1 do kết nối đóng; số pytest hosted của run này chưa xác minh. |
| FFprobe POS_07/POS_08, D-Fire screen, lineage join, ba backend parity | Exit 0 cho từng command. |

11 skip local là năm ca tạo native symlink (WinError 1314), năm ca mutation trên file đang mở (WinError 5) và một ca file đang được dùng (WinError 32). Các bước regression kiểm tra hành vi kỹ thuật. Kết quả khoa học xem verdict riêng ở \`validation_gate_result.json\`. Xem \`command_receipts.json\` để tái lập argv và đối chiếu output hash, \`ci_api_receipt.json\` để kiểm tra run/step.

Hai smoke GPU bị chặn môi trường được giải thích tại \`P1_EXPORT_RUNTIME.md\`. Source và test của dự án giữ nguyên.
