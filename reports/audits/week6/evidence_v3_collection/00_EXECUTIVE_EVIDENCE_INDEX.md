# G2/P2 V3 evidence index

**Disposition** `PARTIAL` for G2/P2, `FAIL` for run #123. This collection does not close either blocker or establish scientific acceptance.

| Item | Evidence label | Result |
| --- | --- | --- |
| Repository and scope | VERIFIED | `vietmaiquoc2k5-max/DACN_NCKH`, branch `week6/technical-closure-20261208`. Target, preflight local HEAD and local remote-tracking ref were `e3c72f72dbc5347bc789cca8e3f80099751637c9`. Preflight tree was clean. Ancestor check exited 0. |
| Commit changes | VERIFIED | Direct parent `2e28aa0d51efad86e67f7d630b26fcf035f5df25`. Four changed files, 345 additions and one deletion. [Commit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e3c72f72dbc5347bc789cca8e3f80099751637c9) |
| Run #123 | VERIFIED | Run `49502051768` completed with `failure` at the target SHA. Ubuntu `test` and Windows `windows-week6` both failed. New test steps completed with failure. Windows symlink capability step completed with success. [GitHub Actions run](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768) |
| Exact CI test execution | NOT_VERIFIED | Workflow source shows both modules passed to pytest. The step executions are verified. Per-module collection/execution, counts and CI failure nodes require raw logs or XML, which could not be downloaded in this session. |
| CI artifacts | VERIFIED / NOT_AVAILABLE | Both archive objects exist and are not expired. Their bytes and internal files were unavailable to the anonymous download request. |
| Local results | VERIFIED | Raw logs and JUnit agree on 38 G2 passes, 11 lifecycle passes, and regression with 421 passes, 11 failures and four deselections. Local and CI result sets remain distinct. |
| Local run source | NOT_VERIFIED | `SOURCE_SHA_NOT_VERIFIED` for a commit recorded within the local test runs. The preserved implementation patch matches the committed implementation byte for byte. That corroborates, but does not replace, source identity recorded at test start. |
| Scientific status | NOT_VERIFIED as a new Gate evaluation | The target commit records `BLOCKED` and `phase_3_eligible=false`. No Gate action or scientific data evaluation was performed during collection. |

### Evidence files

1. [Commit diff and source](01_COMMIT_DIFF_AND_SOURCE.md)
2. [GitHub Actions run #123](02_GITHUB_ACTIONS_RUN_123.md)
3. [Eleven Windows failure nodes](03_WINDOWS_11_FAILURES.md)
4. [Lifecycle test evidence](04_LIFECYCLE_TEST_EVIDENCE.md)
5. [Local test evidence](05_LOCAL_TEST_EVIDENCE.md)
6. [Evidence gaps and risks](06_EVIDENCE_GAPS_AND_RISKS.md)
7. [Raw artifact manifest](07_RAW_ARTIFACT_MANIFEST.md)

The index and seven companion Markdown files are new evidence exports. No test execution, Git mutation, source change, or existing artifact overwrite was performed.
