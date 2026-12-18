# Edge real-browser acceptance

Playwright with installed Microsoft Edge on loopback. Only generated MJPG/MP4 media and synthetic accounts, private directory and source catalog. T18 was visually checked in dark and light Edge contexts. The full Studio scenario covers rapid seek/mark, accepted source frame, pending guard, two intervals, save receipt, refresh, new Studio process and private reviewer isolation. The component scenario checks baseline, VFR and source switch. Actual final process exit 0. Earlier Edge runs confirmed the stale gating issue and showed a paused-seek readiness timeout. An initial standalone HTTP fixture did not implement byte-range responses and rewound to 0 when asked to seek. The final scenario uses the Studio MediaServer for byte ranges.

```text
python.exe : 127.0.0.1 - - [18/Dec/2026 10:40:13] "GET /host.html HTTP/1.1" 200 -
At line:7 char:1
+ & '.\.venv\Scripts\python.exe' -B -m pytest --noconftest -p no:cachep ...
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (127.0.0.1 - - [...HTTP/1.1" 200 -:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError

127.0.0.1 - - [18/Dec/2026 10:40:13] "GET /player.html HTTP/1.1" 200 -
127.0.0.1 - - [18/Dec/2026 10:40:13] code 404, message File not found
127.0.0.1 - - [18/Dec/2026 10:40:13] "GET /favicon.ico HTTP/1.1" 404 -
127.0.0.1 - - [18/Dec/2026 10:40:15] "GET /before.html HTTP/1.1" 200 -
V6.1 VFR seek and mark confirmed: 547.0 ms
Baseline VFR immediate mark: 0.8 ms, emitted stale frame 0.000 s for seek to 0.5 s
.fixture browser rapid seek to confirmed frame: 312.0 ms
.
2 passed in 58.97s
```

## Mixed runtime follow-up

A real Edge session exercised the updated UI against the repository module from the pre-V6.1 Git commit, which has no own_saved_drafts method. The review page displayed restart instructions without an exception or save controls. A clean process using the current module reopened the same synthetic draft from the same SQLite fixture. The test asserted exact equality of that review row before and after both processes.

```text
Mixed UI/backend: restart guidance shown; clean process resumed the identical saved session.
.
1 passed in 29.18s
```

Exit 0. The first run exited 1 because the test's role-based selector missed the Streamlit notes textarea after restart. The corrected locator asserts its actual value. This is an additional scoped test. The prior full-suite result still applies to its original run.

## Final V6.1 / V6.1.1 handoff

The final worktree combines the original timestamp and draft changes with the compatibility guard. The integrated Edge scenario confirms Negative Review, Mark Start, Mark End, Save Draft, refresh, restart and exact draft recovery on the final combination.

```text
fixture browser rapid seek to confirmed frame: 62.0 ms
.
1 passed in 43.63s
```

Exit 0. Synthetic Studio database, accounts and media only. The earlier VFR test and separate runtime-mismatch test are identified above.
