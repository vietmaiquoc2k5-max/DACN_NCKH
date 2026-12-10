# Git preflight

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


- Nhánh \`fix/week6-eof-auditor-closure-20261208\`. HEAD \`5b81e5e244073f3498a61597c026334592a005cf\`. \`origin/main\` \`469992308dae646d37ae2036fb9741ec5338d02e\`. Merge base \`3f9ee7d8858c18059e56915224c8f3715382bdb3\`.
- \`git rev-list --left-right --count HEAD...origin/main\` exit 0, ahead 32, behind 20. \`git status --short --branch --untracked-files=all\` exit 0 ghi nhận worktree sạch trước khi tạo báo cáo.
- \`git log -1\` và \`git show --stat --oneline HEAD\` xác định commit hiện tại có 21 artifact dưới \`reports/audits/week6/final_closure_20261210_144000/\`. \`git diff --stat\` rỗng. Đã đọc workflow \`.github/workflows/ci.yml\`, SHA-256 \`0dc878a35b8f68dc8582f89402e9aed62c868f72dc84a62338ae9fcb5069122f\`, và kiểm tra đủ 20 payload theo manifest trước.
- GitHub Actions run [48499467205](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48499467205) chạy đúng HEAD. HTTP GET và quy trình local có receipt tại \`ci_api_receipt.json\` và \`command_receipts.json\`.
- Trạng thái stop cho các phép đo phụ thuộc dữ liệu: thiếu split-to-training provenance và trust policy được phê duyệt. Báo cáo hiện tại chỉ chạy kiểm tra kỹ thuật độc lập và chuẩn bị review.
