# Phạm vi commit đề xuất

Nhánh `week6/technical-closure-20261208`. Commit và push cần phê duyệt riêng.

1. `fix(week6): retire unsafe scientific publication paths` — các script legacy thay đổi ở `scripts/`, `scripts/run_week6_ablation.py`, `src/event_eval.py` và `tests/test_week6_legacy_publication_guards.py`. Test module cũng bao phủ CLI evidence và detection head CUDA ở nhóm 2; nên bàn giao hai nhóm source cùng một commit nếu cần test được tại từng commit.
2. `feat(week6): add pinned M0 evidence and native CUDA checks` — `scripts/week6/inspect_m0_candidate.py` và `scripts/week6/verify_m0_cuda.py`.
3. `docs(week6): record final blocker closure V3 evidence` — thư mục báo cáo này. Model bytes, dataset, agent scratch, .venv, cache và raw originals ngoài repository dùng đường dẫn namespace trong manifest.

Index đã có `DACN_NCKH.bundle`, `branches.txt` và `commits.txt` từ trước. Lập allowlist tệp cụ thể và dùng phạm vi commit riêng sau khi được duyệt để ba mục này không đi vào commit bàn giao V3.
