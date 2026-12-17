# V6 regression · Windows

| Run | Result | Exit | Evidence |
|---|---|---:|---|
| Initial targeted | 88 passed, 1 failed, 1 skipped | 1 | [Command](targeted_execution.json), [log](targeted_pytest.log) |
| Final targeted including Studio V5.1 workflow | 89 passed, 1 skipped | 0 | [Command](targeted_final_execution.json), [log](targeted_final_pytest.log) |
| Full tests | 1,220 passed, 5 failed, 5 skipped, 0 setup errors; 83 subtests passed | 1 | [Command](full_execution.json), [log](full_pytest.log) |

Initial revocation test changed the signed registry pin. Its first signature failed before the verifier reached the revoked second account. V6 now checks authorization for both participants before verifying detached signatures. Final targeted confirms revocation, identity/revision/source-scope rejections and tamper detection with synthetic keys.

Five full-suite failures are in `tests/test_validation_gate.py`, all WinError 1314 at symlink creation. The cohort symlink fixture was the targeted skip. The full run also has four existing opt-in skips for physical hardware/RTSP and one Pydantic warning. Full suite remains FAIL, with a native Windows privilege blocker. The OpenSSH fixture ran outside the sandbox. All test writes used isolated fixtures. No official experiment was executed.
