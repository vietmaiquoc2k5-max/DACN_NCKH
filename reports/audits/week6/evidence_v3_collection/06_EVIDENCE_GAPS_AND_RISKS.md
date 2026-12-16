# Evidence gaps and residual risks

| Gap | Label | Review consequence |
| --- | --- | --- |
| CI archive bytes, per-job log archive and per-step stdout | NOT_AVAILABLE | The two unexpired CI artifacts are listed. ZIP access returned 401, run/job log access returned 403, and the advertised per-step URLs returned 404. An account with Actions read access can supply the original ZIPs and job logs. |
| Ubuntu and Windows exact pytest counts, module execution, failure nodes and tracebacks | NOT_VERIFIED | Both new pytest steps were executed and marked failure. The GitHub check annotations gave process exit 1. No raw CI transcript or JUnit was available to prove session collection, actual node execution or the exception at a particular node. |
| Windows hosted symlink capability | VERIFIED for the specific probe step | GitHub marked the actual test step successful and the Windows regression then ran. Local WinError 1314 remains real local evidence. The supported inference is narrower than Windows regression compatibility. |
| Applying the 11 local failures to GitHub Actions | NOT_VERIFIED | Local node IDs and WinError values are independently verified. Neither the step failure nor one successful canary identifies the Windows CI failure set. |
| Local source SHA at process start | NOT_VERIFIED | `SOURCE_SHA_NOT_VERIFIED` for the 38 G2 and 11 lifecycle passes. Recovered review patch matches the committed three-file implementation diff. Logs still lack a run-time Git SHA and dirty-worktree digest. |
| Native failure when OS close has not actually released the handle | NOT_VERIFIED | V3 tests cover double fault and check a real descriptor after the fixture closes it. No test proves release when native close fails before releasing the handle. |
| Node.js runtime deprecation warning | VERIFIED | Both GitHub check annotation streams note action runtime coercion from Node.js 20 to 24. No evidence attributes the pytest-step failure to the warning. |
| Scientific Gate and Phase 3 | REPORTED at the target commit | Commit records `BLOCKED`, `phase_3_eligible=false`. No scientific acceptance was asserted from CI or local fixtures, and no live Gate verification was performed. |

**G2/P2 disposition** `PARTIAL`. Run #123 is `FAIL`. Local environment demonstrably blocked the 11 filesystem scenarios as recorded in [03](03_WINDOWS_11_FAILURES.md), but those local failures do not establish the hosted Windows job's failed node set. Securely collect the original ZIPs and logs from [run #123](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49502051768), verify archive digests from [07](07_RAW_ARTIFACT_MANIFEST.md), and reconcile each job and module with the JUnit outcomes before any new closure decision.
