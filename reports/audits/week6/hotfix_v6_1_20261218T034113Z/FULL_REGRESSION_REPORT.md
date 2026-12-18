# Full regression

T19 is covered by the targeted Streamlit/annotation run in TARGETED_REGRESSION.log. T20 is recorded below.

Final full-run exit code 1. The optional browser tests use a separate Playwright run. The previous V6 full run had five Windows symlink permission failures. The first sandbox run exited 1 with FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path
5 failed, 1195 passed, 7 skipped, 1 warning, 30 errors, 81 subtests passed in 352.32s (0:05:52). Its setup failures came from OpenSSH fixture key generation exit 255. The full retry was started before the final focused-test and component adjustments. See the final targeted and browser runs for the final behavior. Paths in this log are redacted.

Isolated camera test retry exit 0.

```text
.                                                                        [100%]
1 passed in 14.83s
```

First sandbox full run summary:

```text
ERROR tests/test_week6_cohort.py::test_exact_exposure_and_excluded_intervals
ERROR tests/test_week6_cohort.py::test_unsigned_and_modified_manifest_rejected
ERROR tests/test_week6_cohort.py::test_time_overlap_with_test_is_rejected - s...
ERROR tests/test_week6_cohort.py::test_duplicate_source_seconds_rejected - su...
ERROR tests/test_week6_cohort.py::test_wrong_id_and_duplicate_hash_are_rejected
ERROR tests/test_week6_cohort.py::test_id_missing_from_registry_is_rejected
ERROR tests/test_week6_cohort.py::test_signed_approval_bytes_cannot_be_changed
ERROR tests/test_week6_cohort.py::test_wrong_role_and_reused_signature_are_rejected
ERROR tests/test_week6_cohort.py::test_signer_policy_hash_and_fixed_roles_are_enforced
ERROR tests/test_week6_cohort.py::test_missing_binary_and_signature_timeout_are_reported
ERROR tests/test_week6_cohort.py::test_reviewer_ids_are_compared_without_case_or_padding
ERROR tests/test_week6_cohort.py::test_source_evidence_rejects_missing_changed_or_traversal_paths[reference0-Missing source]
ERROR tests/test_week6_cohort.py::test_source_evidence_rejects_missing_changed_or_traversal_paths[reference1-File SHA-256 mismatch]
ERROR tests/test_week6_cohort.py::test_source_evidence_rejects_missing_changed_or_traversal_paths[reference2-Path traversal]
ERROR tests/test_week6_cohort.py::test_pts_source_and_duration_must_bind[source_sha256]
ERROR tests/test_week6_cohort.py::test_pts_source_and_duration_must_bind[duration_ms]
ERROR tests/test_week6_cohort.py::test_intervals_must_cover_exactly_the_clip_duration[excluded0]
ERROR tests/test_week6_cohort.py::test_intervals_must_cover_exactly_the_clip_duration[excluded1]
ERROR tests/test_week6_cohort.py::test_duplicate_sha_is_rejected_even_for_clips_outside_the_cohort
ERROR tests/test_week6_cohort.py::test_top_level_manifest_and_symlink_must_stay_inside_root
ERROR tests/test_week6_review_staging.py::test_valid_pair_remains_quarantined
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[tamper-signature]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[identity-distinct]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[revision-authoritative head]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[source-source identity]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[attestation-incomplete]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[scope-validation scope]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[revocation-revoked]
ERROR tests/test_week6_review_staging.py::test_pair_fails_closed[trust_pin-trusted pin]
ERROR tests/test_week6_review_staging.py::test_signed_semantic_disagreement_requires_human_adjudication
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-escape]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_loop_is_invalid_path
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_swap_to_outside_between_resolve_and_open_fails_closed
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path
5 failed, 1195 passed, 7 skipped, 1 warning, 30 errors, 81 subtests passed in 352.32s (0:05:52)
```

Full retry:

```text
.................................................................. [  5%]
................................ [  7%]
................F............................................. [ 12%]
............................................ss.......................... [ 18%]
........................................................................ [ 24%]
........................................................................ [ 30%]
........................................................................ [ 36%]
........................................................................ [ 42%]
........................................................................ [ 47%]
........................FFFF............................................ [ 53%]
...F.................................................................... [ 59%]
................................................................. [ 64%]
.................................................... [ 69%]
........................................................................ [ 74%]
................s....................................................... [ 80%]
........................................................................ [ 86%]
........................................................................ [ 92%]
..............................................s........sss.............. [ 98%]
.......................                                                  [100%]
================================== FAILURES ===================================
_ TestDynamicCameraAndDashboard.test_15_preserve_state_of_unchanged_cameras_and_disconnected_info _
tests\test_dynamic_camera_selection.py:333: in test_15_preserve_state_of_unchanged_cameras_and_disconnected_info
    self.assertEqual(snap1["status"], "PAUSED")
E   AssertionError: 'CONNECTED' != 'PAUSED'
E   - CONNECTED
E   + PAUSED
---------------------------- Captured stdout call -----------------------------
WARNING 'half' is deprecated and will be removed in the future. Use 'quantize' instead.
------------------------------ Captured log call ------------------------------
WARNING  ultralytics:__init__.py:1521 WARNING 'half' is deprecated and will be removed in the future. Use 'quantize' instead.
_ TestValidationGateAuditor.test_symlink_resolution_is_checked_against_approved_root[symlink-within-root] _
tests\test_validation_gate.py:1499: in test_symlink_resolution_is_checked_against_approved_root
    link.symlink_to(target)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\target.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1501: in test_symlink_resolution_is_checked_against_approved_root
    pytest.fail(f"symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\target.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\link.mp4'
_ TestValidationGateAuditor.test_symlink_resolution_is_checked_against_approved_root[symlink-escape] _
tests\test_validation_gate.py:1499: in test_symlink_resolution_is_checked_against_approved_root
    link.symlink_to(target)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che1\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che1\\datasets\\negative_videos\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1501: in test_symlink_resolution_is_checked_against_approved_root
    pytest.fail(f"symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che1\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_resolution_is_che1\\datasets\\negative_videos\\link.mp4'
_________ TestValidationGateAuditor.test_symlink_loop_is_invalid_path _________
tests\test_validation_gate.py:1511: in test_symlink_loop_is_invalid_path
    loop.symlink_to(loop)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1513: in test_symlink_loop_is_invalid_path
    pytest.fail(f"symlink-loop scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink-loop scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4'
_ TestValidationGateAuditor.test_symlink_swap_to_outside_between_resolve_and_open_fails_closed _
tests\test_validation_gate.py:1545: in test_symlink_swap_to_outside_between_resolve_and_open_fails_closed
    pytest.fail(f"symlink-swap scenario not executed because this host cannot create symlinks: {symlink_error[0]}")
E   Failed: symlink-swap scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_swap_to_outside_b0\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_symlink_swap_to_outside_b0\\datasets\\negative_videos\\target.mp4'
___ TestValidationGateAuditor.test_relative_symlink_escape_is_invalid_path ____
tests\test_validation_gate.py:2534: in test_relative_symlink_escape_is_invalid_path
    link.symlink_to(Path("..") / ".." / ".." / "outside_rel.mp4")
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '..\\..\\..\\outside_rel.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_relative_symlink_escape_i0\\datasets\\negative_videos\\sub\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:2536: in test_relative_symlink_escape_is_invalid_path
    pytest.fail(f"relative-symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: relative-symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '..\\..\\..\\outside_rel.mp4' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_relative_symlink_escape_i0\\datasets\\negative_videos\\sub\\link.mp4'
============================== warnings summary ===============================
src\week7_api.py:72
  <repo>\src\week7_api.py:72: PydanticDeprecatedSince20: Pydantic V1 style `@validator` validators are deprecated. You should migrate to Pydantic V2 style `@field_validator` validators, see the migration guide for more details. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.14/migration/
    @validator("latitude", "longitude", pre=True)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
SKIPPED [1] tests\test_gt_studio_v61_browser.py:28: Set GT_STUDIO_BROWSER to run browser acceptance
SKIPPED [1] tests\test_gt_studio_v61_browser.py:141: Set GT_STUDIO_BROWSER to run browser acceptance
SKIPPED [1] tests\test_week6_cohort.py:222: Symlink fixture unavailable: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-59\\test_top_level_manifest_and_sy0\\manifest.json' -> '<temp>\\pytest-of-<user>\\pytest-59\\test_top_level_manifest_and_sy0\\restricted\\manifest.json'
SKIPPED [1] tests\test_week7_integration.py:22: requires explicit four-stream RTSP integration opt-in
SKIPPED [3] tests\test_week7_performance.py:22: requires explicit camera/model hardware benchmark opt-in
FAILED tests/test_dynamic_camera_selection.py::TestDynamicCameraAndDashboard::test_15_preserve_state_of_unchanged_cameras_and_disconnected_info
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-escape]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_loop_is_invalid_path
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_swap_to_outside_between_resolve_and_open_fails_closed
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path
6 failed, 1223 passed, 7 skipped, 1 warning, 83 subtests passed in 309.73s (0:05:09)
```
