# FireWatch — Bàn giao Tuần 8

Bản bàn giao nội bộ chuẩn bị ngày 30/11/2026 cho mốc 07–13/12/2026. Baseline kỹ thuật `fix-4@0275afeb5456428fe88ea9ca71021404f7ad8a67`. Trạng thái khoa học **PARTIAL**. Đọc [sổ bằng chứng](EVIDENCE_REGISTRY.md), [báo cáo](FINAL_SCIENTIFIC_REPORT.md) và [phiếu nghiệm thu](SUPERVISOR_ACCEPTANCE.md).

- [Bản thảo tiếng Anh IEEEtran 6 trang](IEEE_MANUSCRIPT.pdf), [nguồn LaTeX](IEEE_MANUSCRIPT.tex) và [kiểm tra biên dịch](validation/IEEE_COMPLIANCE_REPORT.md). Bản đọc nội bộ tiếng Việt [PDF](IEEE_PAPER_DRAFT.pdf) và [HTML](IEEE_PAPER_DRAFT.html) được lưu để đối chiếu.
- [Slide bảo vệ](DEFENSE_PRESENTATION.html) và [kịch bản quay demo](DEMO_VIDEO_PLAN.md).
- [Kế hoạch tích hợp](INTEGRATION_PLAN.md), [model card](MODEL_CARD.md) và [dataset card](DATASET_CARD.md).
- [Readiness và kiểm chứng môi trường](validation/SKILL_READINESS_REPORT.md).
- [Báo cáo hoàn thiện V3](WEEK8_COMPLETION_REPORT.md), [kiểm kê bàn giao](validation/WEEK8_DELIVERABLE_GAP_REPORT.md), [review ứng viên](validation/INTEGRATION_CANDIDATE_REPORT.md) và [manifest phát hành](RELEASE_FILE_MANIFEST.csv).

## Tái lập tại máy đã có môi trường

```powershell
git status -sb
git rev-parse HEAD
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -m pip check
Get-FileHash best.pt -Algorithm SHA256
.venv/Scripts/python.exe -m streamlit run web_app.py --server.address 127.0.0.1
```

Lệnh Streamlit dành cho diễn tập kỹ thuật trên bản checkout sandbox riêng vì constructor dùng `alerts.db` và `best.pt` theo thư mục chạy. Dùng một video được duyệt đã làm mờ. Chọn ô camera, gán nguồn, bấm nút kết nối/bắt đầu, quan sát trạng thái rồi dừng. Dùng hồ sơ mạng cô lập và không cấu hình đích gửi thật cho demo. Giao diện desktop có điểm vào `app.py`. Tham khảo [hướng dẫn gốc](../../HUONG_DAN_CHAY.md).

Ghi SHA commit, checkpoint SHA-256, phiên bản Python/torch/Ultralytics, hệ điều hành, thiết bị, số luồng, codec/độ phân giải, thời lượng, log và exit code vào thư mục run riêng. `requirements.txt` dùng khoảng phiên bản nên cần bản kê phiên bản chính xác được duyệt trước khi tái lập trên máy khác. Kiểm tra ánh xạ lớp từ metadata checkpoint và YAML. GPU và CPU phải báo riêng theo backend và phạm vi.

Kiểm tra các test đơn vị liên quan theo nhánh đã pin trước khi thử trực tiếp. Test kỹ thuật và demo không có giá trị thay cho khóa OP, test chính thức, bằng chứng RTSP hoặc biên nhận Telegram đầu-cuối.

## Cài đặt và triển khai staging sau phê duyệt

Pin candidate `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` và dùng môi trường riêng. Từ checkout ứng viên, kiểm `requirements.txt`, `requirements-dev.txt`, `Dockerfile`, `docker-compose.yml` và `docs/WEEK7_DEPLOYMENT.md` cùng revision. Cấp môi trường Python có runtime đã duyệt, cài dependencies được pin cho backend cần đo, chạy `python -m pip check`, lưu `python -m pip freeze` cùng receipt. Với test, xem [lệnh và quyền cần có](validation/TEST_ENVIRONMENT_REPORT.md).

Trước khi mở dashboard chỉ bind localhost, dùng DB staging riêng và notifier mock. Cấu hình secret qua môi trường, allowlist RTSP chỉ chứa host được cấp và xác minh bind API thực tế. Với Docker, kiểm `docker compose config --quiet` trên env staging khi CLI và cấu hình được cấp, rồi mới quyết định khởi động. Quản trị sao lưu DB trước migration và kiểm sự kiện cũ trước/sau. Gate khoa học vẫn theo biên nhận E02.

## Kiểm chứng V4

Mở [hồ sơ RC](RELEASE_CANDIDATE_REPORT.md) và [môi trường cô lập](validation/RC_TEST_ENVIRONMENT.md). Gate/OP/pilot raw mà registry đánh dấu cục bộ vẫn ở kho gốc D:/workspace/DACN_NCKH hoặc kho hạn chế, chưa sao sang RC. Đọc lại qua máy có quyền và đối chiếu SHA-256 registry. Dùng loopback và fixtures được cấp trước chạy staging.

## V5 • Bàn giao có kiểm soát

Xem [trạng thái đóng sự cố và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md), [ma trận quyền công bố](validation/PUBLICATION_DECISION_MATRIX.csv) và [checklist MT5](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). PR #4 đã merge vào main. Stage, publish và archive chưa được phê duyệt.

## V6 • Hiện vật và kiểm chứng

[Báo cáo DOCX](FINAL_SCIENTIFIC_REPORT.docx), [slide PPTX có ghi chú](DEFENSE_PRESENTATION.pptx), [receipt V6](validation/V6_STAGING_EXECUTION_RECEIPT.json), [kết quả MT5 staging](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). Archive local đã kiểm khôi phục 6/6, chưa duyệt công bố. Chỉ truy cập các đường dẫn staging/receipt nếu có quyền máy local.
