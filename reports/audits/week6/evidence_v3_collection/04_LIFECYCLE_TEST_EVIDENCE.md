# File-handle lifecycle evidence

**VERIFIED (commit)** at `e3c72f72dbc5347bc789cca8e3f80099751637c9`. `_open_media_file` owns raw descriptors before transferring the leaf descriptor to the stream. `_close_fd_safely` handles raw open cleanup. `_sha256_stream` reads owned stream bytes and `_stat_media_path` supplies pre/post-read file evidence. The commit introduces `_media_stream_for_hashing` between the opener and `verify_media_sha256`. It attempts close once, logs close failure, propagates the original primary exception on the dual-fault path, and translates isolated close failure to an I/O error. The enclosing verifier never returns a hash match after that raised I/O error. [Lifecycle implementation](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/scripts/validate_week6_gate.py#L285) · [Verifier](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/scripts/validate_week6_gate.py#L413)

**VERIFIED (local JUnit)** all eleven cases below passed. Test names are under `tests/test_validation_gate.py::TestValidationGateAuditor`. The pytest exit code was 0. [Local artifacts and source caveat](05_LOCAL_TEST_EVIDENCE.md)

| Path | Exact test suffix | Runtime evidence and kind |
| --- | --- | --- |
| Normal success | `test_media_verification_releases_handles_before_returning[HASH_MATCH]` | Real descriptor and post-return replace/rename/unlink. |
| Digest mismatch after read | `test_media_verification_releases_handles_before_returning[HASH_MISMATCH]` | Real descriptor and post-return replace/rename/unlink. |
| File changes while read handle is open | `test_threaded_in_place_mutation_during_read_fails_closed` | Real in-place mutation and real read; synchronization hook controls timing. The final status is `FILE_CHANGED_DURING_READ` with no SHA. |
| Read exception | `test_media_error_lifecycle[read-UNREADABLE_FILE]` | Injected read failure, real close, one call, post-close `EBADF`, real rename. |
| Post-read stat exception | `test_media_error_lifecycle[post_read_stat-MISSING_FILE]` | Injected `ENOENT` on second stat, real close and post-close checks. |
| Close exception | `test_media_error_lifecycle[close-UNREADABLE_FILE]` | Injected exception after first real close; checks warning, no digest, `EBADF` and rename. |
| Read and close both fail | `test_media_error_lifecycle[read_and_close-UNREADABLE_FILE]` | Injects read EIO and close ELOOP after real close. Primary read classification remains `UNREADABLE_FILE`; secondary error is logged. |
| Stat and close both fail | `test_media_error_lifecycle[stat_and_close-MISSING_FILE]` | Injects post-read stat ENOENT and close ELOOP after real close. Primary stat classification remains `MISSING_FILE`; secondary error is logged. |
| Raw descriptor cleanup | `test_media_fd_cleanup_reports_secondary_failure_and_preserves_primary` | Real descriptor, injected `fdopen` EMFILE, real close followed by injected cleanup EIO. Primary errno EMFILE, secondary warning, one close and post-close `EBADF` are asserted. |
| Disappearance after reading | `test_unit_post_read_disappearance_hook_classifies_missing_file` | Injected post-read stat disappearance, checks `MISSING_FILE` and no digest. |
| Already-closed raw descriptor | `test_open_media_file_fdopen_ebadf_cleanup_does_not_mask_original_exception` | Mocked Windows FD/error sequence verifies `EBADF` during cleanup does not replace `fdopen` EMFILE. |

**VERIFIED (local before/after).** The pre-fix reproduction logged three passes and three failures with exit 1. Failure nodes were close-only, read-plus-close, and stat-plus-close. All report `INVALID_PATH` in place of the expected I/O or missing-file classification in the original reproduction. The V3 fixture logs and JUnit preserve this distinction. [Committed tests](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/tests/test_validation_gate.py#L1850)

**NOT_VERIFIED.** Native release if the underlying OS close fails before it releases the handle; exact behavior on the hosted runner for these nodes; successful native replacement/unlink while the local Windows stream stays open. The injected faults exercise error precedence and real release where the fixture closes first. The mocks are independent of the genuine symlink and mutation-race fixtures in [03](03_WINDOWS_11_FAILURES.md).
