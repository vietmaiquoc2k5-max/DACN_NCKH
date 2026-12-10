# Git preflight — Week 6

- Repository `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`.
- HEAD và remote Week 6 `6e13ea0b16e7ef8944ec0d5448d33b1d0083ab78`.
- Nhánh `fix/week6-eof-auditor-closure-20261208`.
- Workspace sạch khi bắt đầu. `git ls-remote --heads origin` xác minh các ref từ GitHub.
- Merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Với thứ tự `origin/main...HEAD`, kết quả `20 31` nghĩa là Week 6 chậm 20 và đi trước 31 commit.
- [CI đúng HEAD](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48491325950) hoàn tất thành công. Log SHA-256 `be8b7a4db4b1b631a78a71125d9a7e7078a4b689cf7eaa7db3fa438d4fc5b8cb`.
- Python hiện tại kiểm tra artifact trên checkout này. CI checkout có 1.095 bài đạt, 8 skip và 10 private-catalog deselected.

| Ref GitHub | SHA |
| --- | --- |
| `main` | `469992308dae646d37ae2036fb9741ec5338d02e` |
| `fix/week6-eof-auditor-closure-20261208` | `6e13ea0b16e7ef8944ec0d5448d33b1d0083ab78` |
| `audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` |
| `week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` |
| `sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` |
| `release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` |
| `publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` |
| `optimization/firewatch-v2` | `9ea5d176487407cd240d450b3122a12a1c6f8d52` |

## Diff từ snapshot của đề bài

```
A	reports/audits/week6/EVIDENCE_RERUN_20261210_133912.md
```

## Diff từ commit triển khai V6

```
A	reports/audits/week6/EVIDENCE_RERUN_20261210_133912.md
A	reports/audits/week6/file_discovery_20261210_125951/FILE_DISCOVERY_REPORT.md
A	reports/audits/week6/file_discovery_20261210_125951/shareable/USER_ACTION_REQUIRED.md
A	reports/audits/week6/file_discovery_20261210_125951/shareable/human_review_60_inventory.csv
A	reports/audits/week6/file_discovery_20261210_125951/shareable/missing_files.csv
A	reports/audits/week6/file_discovery_20261210_125951/shareable/mt2_checkpoint_inventory.csv
A	reports/audits/week6/file_discovery_20261210_125951/shareable/negative_13_inventory.csv
A	reports/audits/week6/file_discovery_20261210_125951/shareable/positive_5_inventory.csv
A	reports/audits/week6/file_discovery_20261210_125951/shareable/sha256_verification.csv
```

Các diff trên là báo cáo hoặc bảng đọc trong Chat. Các receipt parity và benchmark V5/V6 được đối chiếu SHA và tái sử dụng. CI toàn bộ trên HEAD đã hoàn tất. Lượt pytest local tập trung vào catalog riêng và fail-closed checks để có bằng chứng vật lý ngoài môi trường hosted.
