# Commit diff and source evidence

**VERIFIED** from Git objects. Before creating the evidence directory, branch `week6/technical-closure-20261208` had clean status, HEAD `e3c72f72dbc5347bc789cca8e3f80099751637c9` and the same local remote-tracking SHA. `git merge-base --is-ancestor e3c72f72dbc5347bc789cca8e3f80099751637c9 week6/technical-closure-20261208` exited `0`. The commit's direct parent is `2e28aa0d51efad86e67f7d630b26fcf035f5df25`.

| Change | File | Add / delete | Evidence |
| --- | --- | ---: | --- |
| M | `.github/workflows/ci.yml` | 98 / 0 | Explicit Ubuntu pytest step, Windows job, artifact upload, capability check. |
| A | `reports/audits/week6/G2_P2_IMPLEMENTATION_V3_EVIDENCE.md` | 117 / 0 | Pre-commit V3 review report. |
| M | `scripts/validate_week6_gate.py` | 21 / 1 | Added stream context manager and substituted it at the verifier's stream-open call. |
| M | `tests/test_validation_gate.py` | 109 / 0 | Five parametrized error cases and one raw-descriptor cleanup case. |

The full four-file diff is available from the [GitHub commit diff](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e3c72f72dbc5347bc789cca8e3f80099751637c9.diff). Review the [committed workflow](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/.github/workflows/ci.yml#L52), [stream wrapper](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/scripts/validate_week6_gate.py#L305), and [new tests](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/tests/test_validation_gate.py#L1850).

The three-file implementation diff emitted by `git -c core.safecrlf=false diff --binary 2e28aa0d51efad86e67f7d630b26fcf035f5df25 e3c72f72dbc5347bc789cca8e3f80099751637c9 -- .github/workflows/ci.yml scripts/validate_week6_gate.py tests/test_validation_gate.py` matched the existing V3 review patch byte for byte. SHA-256 `3ed6509337fcfad0051695e2251f5ac38069e290b437a56a5997f439e0d3d689`, 12,050 bytes.

## Lifecycle diff

```diff
-        with _open_media_file(resolved, root) as stream:
+        with _media_stream_for_hashing(resolved, root) as stream:
```

`_open_media_file()` still owns the raw descriptor until `os.fdopen()` succeeds. `_close_fd_safely()` handles cleanup before transfer. The added `_media_stream_for_hashing()` attempts close once. It logs a secondary close exception with traceback while preserving the primary error. A standalone close exception is chained into `OSError(EIO)`; the verifier's existing classifier maps this to `UNREADABLE_FILE`. Read, pre/post-read stat, identity comparison and digest validation still run through the original verifier. The failure fixtures exercise the public verification path rather than only calling the wrapper. Details and limitations are in [04](04_LIFECYCLE_TEST_EVIDENCE.md).

**Commands and exits.** `git --no-optional-locks status --short --branch`, `git rev-parse HEAD origin/week6/technical-closure-20261208`, `git merge-base --is-ancestor …`, `git show --stat e3c72f72`, `git diff-tree --no-commit-id --name-status -r e3c72f72`, `git show e3c72f72:.github/workflows/ci.yml`, source diff inspection and the Python byte/hash comparison exited 0. These checks inspect Git objects. They do not assert what source a historical pytest process loaded.
