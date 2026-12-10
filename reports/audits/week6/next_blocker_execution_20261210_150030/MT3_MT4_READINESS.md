# MT3 và MT4 · Readiness

Run \`20261210_150030\` · commit \`5b81e5e244073f3498a61597c026334592a005cf\`


- **MT3 BLOCKED / NOT_RUN.** Lệnh \`python -B -m scripts.validate_week6_gate --output-dir <RUN_TEMP>/gate\` exit 0, verdict \`BLOCKED\`, \`phase_3_eligible=false\`. Agreed positives 0/5, negatives verified 0/13, admissible exposure 0/18.000 giây. FAR \`NOT_ESTIMABLE\`. Gate yêu cầu trust root/signature policy và physical split/checkpoint lineage. Phase 3, MT3, ablation khoa học và khóa OP đều \`NOT_RUN\`.
- **MT4 pilot FAIL; nghiệm thu NOT_RUN.** \`mt4_pilot_reconciliation.json\` ghi 9 SHA đầu vào, ba checkpoint pilot và receipt seed 42 khớp M0 chung \`f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6\`. Hai chiến lược freeze/replay có trạng thái backbone trước/sau giống nhau, trainable neck cùng detection head theo parameter lists. Replay thực tế 147/732 lượt, tức 20,08% do phép làm tròn \`ceil(585/4)\`.
- \`runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv\` SHA-256 \`5394a5c203d95887335c8af6aac2dc994fa352e1869d6e5f0d62d20a6b323d65\`, scope validation. Replay đạt +1,58 điểm % VN và −3,05 điểm % D-Fire, dưới tiêu chí +5 và vượt mức giảm cho phép 2 điểm %. Independent Test, seed 123/456, quyết định chọn model và OP còn thiếu.
