# Nhật ký kiểm chứng

- Đọc Git index và publication blob bằng git cat-file, đối chiếu SHA-256 working bytes với TEST_RECEIPT.json và chuẩn hóa CRLF → LF. Exit 0.
- python -B -m scripts.week6.analyze_dfire_v9_2 --repo . --inventory <V8 pin>/DFIRE_PHYSICAL_INVENTORY.csv --edges <V8 pin>/DFIRE_NEAR_DUPLICATE_CANDIDATES.csv --output <scratch>. Exit 0.
- python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests/test_dfire_v9_2_review.py tests/test_bbox_qa.py tests/test_bbox_resolution.py tests/test_week6_remediation_v9_1.py tests/test_gt_studio_ui.py tests/test_week6_gate_fail_closed.py.
- Edge: GT_DFIRE_BROWSER=<Edge>, PYTHONPATH=<temporary Playwright 1.59.0>, python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests/test_dfire_v9_2_review.py -k browser.
- Full Windows UAC: python -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests --basetemp <fixture-temp>. Browser opt-in chạy riêng.
- python -B -m scripts.validate_week6_gate --gt-worksheet runs/audits/week6/validation_gt_review_worksheet.csv --events-jsonl data/ground_truth/events.jsonl --neg-manifest runs/audits/week6/validation_negative_review_manifest.csv --split-manifest datasets/vn_dataset/split_manifest.csv --far-recon runs/audits/week6/far_exposure_reconciliation.json --output-dir <scratch>.
- Đối chiếu read-only V9 snapshot với SQLite hiện tại, rehash Test images/labels, checkpoints và manifests. Không có thay đổi khóa review.
