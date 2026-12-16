# V4 Git handoff proposal

Proposed single commit message:

`feat(week6): incremental human review and error catalog closure v4`

Explicit code and test scope:

- `ground_truth_studio/app.py`
- `ground_truth_studio/m0_catalog.py`
- `ground_truth_studio/m0_reviews.py`
- `ground_truth_studio/m0_page.py`
- `ground_truth_studio/negative_exposure.py`
- `scripts/week6/prepare_negative_exposure_review.py`
- `tests/test_gt_studio_m0_reviews.py`
- `tests/test_gt_studio_negative_exposure.py`

Evidence scope is the files listed in [RUN_MANIFEST.json](RUN_MANIFEST.json) and the manifest itself. Before publication, recheck the branch and remote SHA, fingerprint and checksums, then create a path-limited commit that leaves the user's three pre-staged files byte-for-byte intact. Push the Week 6 ref after explicit approval. Publication SHA is pending.
