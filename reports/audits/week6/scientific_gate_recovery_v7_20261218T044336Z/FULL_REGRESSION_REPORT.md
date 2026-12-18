# Full regression

Exit 1. 5 failed, 1230 passed, 8 skipped, 1 warning, 83 subtests passed in 382.52s (0:06:22). The first run also failed on a V7 fixture attempting to modify an immutable submission. The fixture now verifies the immutable trigger and corrupts only the synthetic audit digest to test rejection. The final focused suite covers the final authorization assertions. The separate Edge case was added after collection of the full suite. Preserve all existing failures and skips.

```text
.................................................................. [  5%]
................................ [  7%]
.............................................................. [ 12%]
.............................................sss........................ [ 18%]
........................................................................ [ 24%]
........................................................................ [ 30%]
........................................................................ [ 36%]
........................................................................ [ 41%]
........................................................................ [ 47%]
..........................FFFF.......................................... [ 53%]
.....F.................................................................. [ 59%]
..................................................................................................................... [ 68%]
........................................................................ [ 74%]
..................s..................................................... [ 80%]
........................................................................ [ 86%]
........................................................................ [ 91%]
.....................................................s........sss....... [ 97%]
..............................                                           [100%]
================================== FAILURES ===================================
_ TestValidationGateAuditor.test_symlink_resolution_is_checked_against_approved_root[symlink-within-root] _
tests\test_validation_gate.py:1499: in test_symlink_resolution_is_checked_against_approved_root
    link.symlink_to(target)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\target.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1501: in test_symlink_resolution_is_checked_against_approved_root
    pytest.fail(f"symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\target.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che0\\datasets\\negative_videos\\link.mp4'
_ TestValidationGateAuditor.test_symlink_resolution_is_checked_against_approved_root[symlink-escape] _
tests\test_validation_gate.py:1499: in test_symlink_resolution_is_checked_against_approved_root
    link.symlink_to(target)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che1\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che1\\datasets\\negative_videos\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1501: in test_symlink_resolution_is_checked_against_approved_root
    pytest.fail(f"symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che1\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_resolution_is_che1\\datasets\\negative_videos\\link.mp4'
_________ TestValidationGateAuditor.test_symlink_loop_is_invalid_path _________
tests\test_validation_gate.py:1511: in test_symlink_loop_is_invalid_path
    loop.symlink_to(loop)
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:1513: in test_symlink_loop_is_invalid_path
    pytest.fail(f"symlink-loop scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: symlink-loop scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_loop_is_invalid_p0\\datasets\\negative_videos\\loop.mp4'
_ TestValidationGateAuditor.test_symlink_swap_to_outside_between_resolve_and_open_fails_closed _
tests\test_validation_gate.py:1545: in test_symlink_swap_to_outside_between_resolve_and_open_fails_closed
    pytest.fail(f"symlink-swap scenario not executed because this host cannot create symlinks: {symlink_error[0]}")
E   Failed: symlink-swap scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_swap_to_outside_b0\\outside.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_symlink_swap_to_outside_b0\\datasets\\negative_videos\\target.mp4'
___ TestValidationGateAuditor.test_relative_symlink_escape_is_invalid_path ____
tests\test_validation_gate.py:2534: in test_relative_symlink_escape_is_invalid_path
    link.symlink_to(Path("..") / ".." / ".." / "outside_rel.mp4")
<user-home>\AppData\Local\Programs\Python\Python310\lib\pathlib.py:1255: in symlink_to
    self._accessor.symlink(target, self, target_is_directory)
E   OSError: [WinError 1314] A required privilege is not held by the client: '..\\..\\..\\outside_rel.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_relative_symlink_escape_i0\\datasets\\negative_videos\\sub\\link.mp4'

During handling of the above exception, another exception occurred:
tests\test_validation_gate.py:2536: in test_relative_symlink_escape_is_invalid_path
    pytest.fail(f"relative-symlink scenario not executed because this host cannot create symlinks: {exc}")
E   Failed: relative-symlink scenario not executed because this host cannot create symlinks: [WinError 1314] A required privilege is not held by the client: '..\\..\\..\\outside_rel.mp4' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_relative_symlink_escape_i0\\datasets\\negative_videos\\sub\\link.mp4'
============================== warnings summary ===============================
src\week7_api.py:72
  <repo>\src\week7_api.py:72: PydanticDeprecatedSince20: Pydantic V1 style `@validator` validators are deprecated. You should migrate to Pydantic V2 style `@field_validator` validators, see the migration guide for more details. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.14/migration/
    @validator("latitude", "longitude", pre=True)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
SKIPPED [1] tests\test_gt_studio_v61_browser.py:164: Set GT_STUDIO_BROWSER to run browser acceptance
SKIPPED [1] tests\test_gt_studio_v61_browser.py:28: Set GT_STUDIO_BROWSER to run browser acceptance
SKIPPED [1] tests\test_gt_studio_v61_browser.py:202: Set GT_STUDIO_BROWSER to run browser acceptance
SKIPPED [1] tests\test_week6_cohort.py:222: Symlink fixture unavailable: [WinError 1314] A required privilege is not held by the client: '<temp>\\pytest-of-<user>\\pytest-64\\test_top_level_manifest_and_sy0\\manifest.json' -> '<temp>\\pytest-of-<user>\\pytest-64\\test_top_level_manifest_and_sy0\\restricted\\manifest.json'
SKIPPED [1] tests\test_week7_integration.py:22: requires explicit four-stream RTSP integration opt-in
SKIPPED [3] tests\test_week7_performance.py:22: requires explicit camera/model hardware benchmark opt-in
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-within-root]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_resolution_is_checked_against_approved_root[symlink-escape]
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_loop_is_invalid_path
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_symlink_swap_to_outside_between_resolve_and_open_fails_closed
FAILED tests/test_validation_gate.py::TestValidationGateAuditor::test_relative_symlink_escape_is_invalid_path
5 failed, 1230 passed, 8 skipped, 1 warning, 83 subtests passed in 382.52s (0:06:22)
```
