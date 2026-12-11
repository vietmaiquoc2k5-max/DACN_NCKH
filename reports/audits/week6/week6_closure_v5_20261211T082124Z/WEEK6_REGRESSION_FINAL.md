# Week 6 regression · V5

| Windows suite | Exit | Result |
|---|---:|---|
| Validation Gate standalone | 1 | 200 passed, 11 failed in required filesystem scenarios |
| First broad attempt in sandbox | 1 | 1,040 passed, 11 failed, 20 setup errors, 6 skipped, 4 deselected |
| Unrestricted broad attempt before timer-tolerance correction | 1 | 1,064 passed, 12 failed, 5 skipped, 4 deselected |
| Unrestricted 23-file teardown probe | 0 | 237 passed, 2 skipped |
| Final unrestricted broad suite | 1 | 1,065 passed, 11 environment failures, 5 skipped, 4 deselected, 83 subtests passed |

The standalone and unrestricted runs reproduced five WinError 1314 cases where symlink creation requires a permission this host lacks, and six WinError 5/32 cases where Windows prevents replacement, unlink or directory rename with the file open. The tests exercise filesystem behavior and explicitly fail when the scenario cannot be executed. Preserving these tests retains the product Gate's original fail-closed coverage. [Failure matrix](raw/validation_gate_failure_matrix.csv) · [Gate log](raw/validation_gate.log)

The sandbox attempt also showed 20 OpenSSH nonzero setup exits and Git Bash signal-pipe access failures in two skipped clone cases. The unrestricted run completed those fixtures. One V5 benchmark test required elapsed `perf_counter` inference timing to be at least the exact nominal sleep delay and measured 99.615 ms for four nominal 25 ms sleeps. The revised assertion allows Windows timer granularity. Queue capacity, drops, backpressure and cleanup assertions remain strict. [Sandbox log](raw/broad.log) · [Unrestricted first log](raw/broad_windows.log)

The archived V4 targeted process exited with `-1073741816` (`0xC0000008`, invalid handle) after pytest printed its summary. The archived command describes 23 files without naming all of them. V5 ran an explicitly enumerated 23-file equivalent probe, and its unrestricted process returned 0 with 237 passed and 2 skips. V4's faulting native module remains unverified. The final scoped suite passed all 60 tests with process exit 0. The final broad suite returned exit 1 with only the 11 known Gate OS failures and no setup errors. [Final scope](raw/targeted_final.log) · [Final broad log](raw/broad_windows_final.log) [V5 probe command](raw/teardown_windows.command.txt) · [V5 probe log](raw/teardown_windows.log)

**POSIX broad suite NOT_RUN.** WSL is absent on the Windows host. The fetched V4 SHA has a successful GitHub Actions run on Ubuntu for its workflow's test selection. That workflow does not run the broad suite's standalone `tests/test_validation_gate.py` suite. [Reference Actions run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48738628888)


