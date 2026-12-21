# Week 6 V19 CI and regression

GitHub Actions at `c67de3d1` passed three jobs. At `dae635343f4f68a20f22bb1ab32a2a5ef4729c55`, Ubuntu and Windows passed. Studio Browser recorded 11 passed and one failure in `test_browser_manual_confirm_next_and_restore_position`. The confirm request was rejected by validation, and the next image did not render. [Passing run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50649168909) · [Failing browser job](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50651023551/job/156292376928)

The instrumented browser test waits for the read-only canvas after the mode changes, supplies the review note, attests the result and checks the saved history and position after reload. The unmodified targeted test passed locally, so the hosted failure was intermittent across the inspected environments. There are no new skips or xfails.

- `browser-baseline` PASS (exit `0`) 1 passed, 31 deselected in 102.66s (0:01:42)
- `browser-focused` PASS (exit `0`) 1 passed in 38.64s
- `browser-final` NOT_RUN (exit `None`)
- `targeted` PASS (exit `0`) 179 passed, 7 deselected in 98.83s (0:01:38)
- `integration-diagnostic` PASS (exit `0`) 2 passed in 15.02s
- `full-final` INCOMPLETE (exit `None`)
- `full` INCOMPLETE (exit `None`)
- `full-sequential` FAIL (exit `1`) 2 failed, 1365 passed, 21 skipped, 1 warning, 9 errors, 92 subtests passed in 423.25s (0:07:03)
- `authority-fixture` PASS (exit `0`) 18 passed in 18.48s
- `m0-restored` PASS (exit `0`) 10 passed in 0.59s
- `browser-sequential` PASS (exit `0`) 12 passed, 32 deselected in 361.02s (0:06:01)
- `full-reconciled` PASS (exit `0`) 1377 passed, 20 skipped, 1 warning, 92 subtests passed in 434.48s (0:07:14)
- `additional-default` PASS (exit `0`) 12 passed in 0.86s

The V18.1 local receipt recorded 1,392 passed, 17 skipped and 92 subtests passed. The new Windows results are recorded separately. Hosted Linux/Windows results for the uncommitted V19 diff are pending publication approval.

The interrupted full Windows run collected 1,397 items. Its partial log contains 207 passed, 20 failed, and 10 skipped before a Streamlit/Python thread dump. These are observed outcomes from the partial log, not a full regression summary. The two dashboard/camera tests selected for diagnosis both passed when retried in isolation. The sequential results are recorded separately.

The first complete sequential run had 1,365 passed, 21 skipped, two failed and nine setup errors. The canonical mismatch test expected a local AVI untracked on GitHub and now uses synthetic bytes under pytest temporary storage. Portability and manifest targeted regression passed 18 tests. The other ten failures/errors depended on the local-only archived M0 run and its digests. Only matching ignored artifacts were restored for verification. Rehydration receipt `{"status": "PASS", "pinned_required_files": 89, "copied_ignored_files": 87, "already_present_pinned_files": 2}`.

The V19 checkout used CRLF for the experiment protocol and the archived M0 evidence report, changing their raw hashes. `.gitattributes` now forces LF for both existing artifacts. Their file contents stay unchanged and the worktree matches the published byte pins.
