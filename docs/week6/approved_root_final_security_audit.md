# FireWatch final approved-root security audit

## 1. Executive decision

**BLOCKED.** The validator canonicalizes the configured root before inspecting the original path components. The Windows API documents opening relative to a directory handle. Evidence is still missing for a no-follow component open, identity on the handle that supplies the bytes, and media alias compatibility. CI #124 predates any implementation of that design.

## 2. GitHub identity

| Item | GitHub evidence |
| --- | --- |
| `week6/technical-closure-20261208` at audit time | [`a50028b1f7e1ec08dc5f0d103ffb6a118254aab5`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5), `docs(week6): record approved media root security review` |
| Parent | [`c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364) |
| Grandparent | [`e3c72f72dbc5347bc789cca8e3f80099751637c9`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e3c72f72dbc5347bc789cca8e3f80099751637c9) |
| `main` | `cdb403f8a04036c33702c6ac0b8f73de0d707e0b` |
| Merge base | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| Week 6 relative to `main` | 86 commits ahead and 21 behind. [GitHub comparison](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/cdb403f8a04036c33702c6ac0b8f73de0d707e0b...a50028b1f7e1ec08dc5f0d103ffb6a118254aab5) |

## 3. Commit scope and diff

- [`a50028b1`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5.diff) added only the 82-line review document. Its illustrative diff describes a future change.
- [`c4ee801a`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364.diff) changed the validator's root error mapping and pre-read checks, the regression fixtures, and Windows dependency setup in CI.
- [`e3c72f72`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e3c72f72dbc5347bc789cca8e3f80099751637c9.diff) added stream error-preserving cleanup, lifecycle tests, direct pytest steps and artifact upload, and the G2/P2 evidence report.

The validator, tests, workflow and negative ingestion module have different blobs on `main` and Week 6. The ingestion YAML has the same blob. The Week 6 review document is new on Week 6. Main still looks for media through a legacy path/list lookup and can mark manifest hashes as matching when no media file is found. Wiring a bound opener into that path would alter main's acceptance behavior and requires its own review. [Main lookup](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cdb403f8a04036c33702c6ac0b8f73de0d707e0b/scripts/validate_week6_gate.py#L152-L163) · [Main hash decision](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cdb403f8a04036c33702c6ac0b8f73de0d707e0b/scripts/validate_week6_gate.py#L451-L477)

## 4. Source findings

The full committed validator, test module, workflow and review document were retrieved from GitHub raw endpoints. The audit also read committed ingestion configuration/module and threat-model/evidence documents. The validator contains the production call at line 1401 and the loader call at line 583. The tests invoke `verify_media_sha256()` directly, including the media symlink case. The separate `_resolve_video_path()` at lines 587–600 is called from the positive-video lookup near line 873. It is outside the proposed negative media hashing change. GitHub code search returned HTTP 403, so caller coverage outside the inspected files is `NOT VERIFIED`. [Gate callers](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L580) · [Hash call](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L1401) · [Direct test caller](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L1491-L1504)

| Function | Actual behavior | Assessment |
| --- | --- | --- |
| Load approved root | Reads `storage.negative_videos_dir`, rejects absolute paths and `..`, then resolves the configured path. [Lines 88–127](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L88-L127) | Medium severity. Original root and ancestor alias information can be lost. |
| Root containment | Loader and verifier check the canonical destination against the repository. [Lines 117–120](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L117-L120) · [Lines 368–378](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L368-L378) | A fixed external destination is rejected. An internal alias can select a different directory within the repo. |
| Root identity | `lstat` checks type, symlink and reparse attributes and returns `(st_dev, st_ino)` after canonicalization. [Lines 162–181](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L162-L181) | Original ancestor identity is not retained. |
| POSIX open | Opens root by full path, checks directory type with `fstat`, and uses `dir_fd` with no-follow below root. [Lines 225–268](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L225-L268) | Missing comparison between the opened root FD and the prior root identity. Root ancestors are outside the component walk. |
| Windows open | Calls `lstat` on the canonical path components and then `os.open` on a path. [Lines 270–290](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L270-L290) | Separate lookups leave a check-to-open window. Opening is not anchored to a directory handle. |
| Alias resolution | Rejects traversal and resolves media to a contained canonical target. [Lines 389–417](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L389-L417) | Final containment does not describe every intermediate hop. |
| Media open and SHA-256 | Requires a regular file by `fstat`, creates a binary stream, then hashes bytes from that stream. [Lines 299–309](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L299-L309) · [Lines 344–348](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L344-L348) | Same stream supplies bytes. The digest authenticates bytes against the expected hash. It does not make the file immutable. |
| Pre/post-read checks | Compares root identity, descriptor metadata, resolved path and alias target before and after hashing. [Lines 419–483](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L419-L483) | Detects observed changes. A transient rename restored before the next observation can escape detection. |
| Error mapping and cleanup | Maps missing file, permission, nonregular file and root errors, closes raw FD on partial open, and keeps the primary exception if stream close also fails. [Error mapping](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L455-L483) · [Cleanup](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L299-L333) | Preserve primary error and one owner at a time. A reported close error alone cannot prove the OS released the handle. |

## 5. POSIX design

Start from a trusted repository FD and retain the declared relative components. For each component, obtain no-follow metadata relative to its parent FD, open with `O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC`, and compare `fstat` type and device/inode with that observation and the loader binding. Keep the repository and approved-root FDs open through verification. Open regular media relative to the pinned root, hash directly from that FD, and repeat root-chain, alias-target and descriptor checks before accepting the digest. Reject any discrepancy before hashing when observable, and discard the digest for discrepancies found afterwards. Close owned resources in reverse order. [Python `dir_fd` and no-follow support](https://docs.python.org/3.10/library/os.html#os.supports_dir_fd) · [Linux open semantics](https://man7.org/linux/man-pages/man2/open.2.html)

The repository FD must itself come from a trusted path or a trusted caller. Component-by-component open controls symlink following when each entry is opened. A concurrent rename can move a directory already represented by an FD. Path containment, object identity and continuous namespace containment therefore require separate reasoning. If mount traversal is in scope, require an isolated mount namespace or a Linux backend that enforces `openat2` with `RESOLVE_NO_XDEV` for covered lookups. Comparing `st_dev` alone misses some bind mounts. Neither that flag nor pre/post checks make bytes immutable under concurrent writes. That requires qualified access controls or an immutable snapshot. [Linux `openat2`](https://man7.org/linux/man-pages/man2/openat2.2.html) · [Week 6 trust model](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/reports/audits/week6/TRUST_POLICY_V1_THREAT_MODEL.md)

## 6. Windows API review

| Question | Documented behavior and remaining evidence |
| --- | --- |
| 1. Relative open | `NtCreateFile` takes `OBJECT_ATTRIBUTES.RootDirectory` and a relative `UNICODE_STRING` in `ObjectName`, and returns `NTSTATUS` and a handle. The adapter must submit exactly one name component for each step. [NtCreateFile](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile) |
| 2. Inspect a reparse object | `CreateFileW` on an existing object can use `FILE_FLAG_OPEN_REPARSE_POINT` for the named object, and `FILE_FLAG_BACKUP_SEMANTICS` to obtain a directory handle. This is a path-based API. Native `FILE_OPEN_REPARSE_POINT` is a candidate for the one-component relative operation. Its behavior in the proposed adapter remains `NOT VERIFIED`. [CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) · [NtCreateFile](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile) |
| 3. Proposed combined flags | `OBJ_DONT_REPARSE` is described in the structure documentation. The user-mode API page describes `Attributes` more narrowly and omits `FILE_OPEN_REPARSE_POINT` from options listed as compatible with `FILE_DIRECTORY_FILE`. There is no sufficient documented basis here for using all three flags together. [OBJECT_ATTRIBUTES](https://learn.microsoft.com/en-us/windows/win32/api/ntdef/ns-ntdef-_object_attributes) · [CreateOptions](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile) |
| 4. Ordinary directory | `FILE_OPEN` opens an existing object and `FILE_DIRECTORY_FILE` requires a directory. An ordinary directory must also open under the exact one-component no-follow mode selected for the adapter. That outcome is `NOT VERIFIED`. [NtCreateFile](https://learn.microsoft.com/en-us/windows/win32/api/winternl/nf-winternl-ntcreatefile) |
| 5. Reparse tag | `GetFileInformationByHandleEx(FileAttributeTagInfo)` fills `FILE_ATTRIBUTE_TAG_INFO` from the passed handle. The adapter must show the queried handle belongs to the entry itself and reject reparse attributes/tags on the root chain. [FileAttributeTagInfo](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_attribute_tag_info) |
| 6. Identity | `FileIdInfo` returns `VolumeSerialNumber` and `FileId` on the passed handle. NTFS is the first target. ReFS requires separate evidence and its 128-bit ID cannot be replaced by a 64-bit fallback. [FileIdInfo](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info) · [ReFS caveat](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/ns-fileapi-by_handle_file_information) |
| 7. Compare identities | Comparing observations on handles confirms object identity at those observations. Opening, querying and reading each object through its retained handle avoids an independent path reopen. Pre/post comparisons still leave a namespace race interval. Retain observed IDs and adapter trace as native evidence. [Handle information API](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex) |
| 8. Ownership | The adapter owns the raw `HANDLE` until `_open_osfhandle` succeeds. The CRT FD then owns it. A successful `fdopen` transfers FD ownership to the stream. On failure close only through the current owner. Preserve binary reads and the primary error. [CRT contract](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/open-osfhandle) |
| 9. Errors | Missing root capability/identity or inability to validate the root chain maps to `INVALID_ROOT` in the verifier and `DATASET_ROOT_INVALID` in the loader. Preserve media missing and permission/read errors as `MISSING_FILE` and `UNREADABLE_FILE`. `BLOCKED_ENVIRONMENT` describes a CI capability failure. Retain native error and operation for diagnostics. |
| 10. Full protected path | Relative lookup and handle metadata are documented primitives. Their availability individually does not establish a supported end-to-end adapter. Require native evidence and fail closed without a path fallback. |

## 7. Media alias contract

| Situation | Current source/test and behavior to preserve |
| --- | --- |
| Stable in-root alias | Committed test expects `HASH_MATCH` with matching bytes. Resolve may propose a target, but the new design must open it beneath the pinned root before reading. |
| External alias | `INVALID_PATH`. A pre-read rejection must read zero media bytes. |
| Intermediate alias | Source uses final canonical containment. `Path.resolve()` can look up metadata outside root even if the final target is inside. A resolver that constrains every hop could reject a formerly admissible chain. Capture a baseline before changing that policy. |
| Alias retargeted | If the observed target escapes, return `INVALID_PATH`. If it changes within root, return `FILE_CHANGED_DURING_READ`. Discard a partial digest if the change is found after reading starts. |
| Alias object replaced with the same target | Current checks compare the resolved target and target identity. They do not separately require stable alias-object identity. Keep this behavior pending an explicit contract change. |
| Target replaced or moved | A persistent identity/path mismatch returns `FILE_CHANGED_DURING_READ`. An absent path can return `MISSING_FILE` under existing mapping. A move reverted between checks can escape observation. |
| Traversal `..` | `INVALID_PATH` before reading. |
| Bytes change during hash | Respond to the observed file metadata/identity change with `FILE_CHANGED_DURING_READ`. A digest mismatch follows the existing `HASH_MISMATCH` contract. Hash observations cannot exclude all concurrent writes. |

[Alias test and expected statuses](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L1491-L1516) · [Target swap cases](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L1549-L1603) · [Alias and digest mapping](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/scripts/validate_week6_gate.py#L389-L483)

## 8. Test and CI evidence

The committed workflow invokes the pytest validator module explicitly on Ubuntu and Windows. The Windows command excludes node IDs matching `benchmark_provenance`, `backend_output_parity`, `image_runner_rejects_event_axes_after_authorization` and `dry_run_resume`. The inspected validator module has no explicit skip/xfail marker for these root cases. Source selection gives no per-node outcome. The Windows preflight creates a real **file** symlink and maps privilege error 1314 to `BLOCKED_ENVIRONMENT`. Root junctions and native directory-relative opening require separate coverage. [Ubuntu selection](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/.github/workflows/ci.yml#L52-L71) · [Windows probe and selection](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/.github/workflows/ci.yml#L110-L152)

| Coverage in committed test source | Evidence class and limitation |
| --- | --- |
| Root symlink, identity mismatch, root replacement | Phase-based mocked metadata tests at line 2685. The during-read case changes the simulated observation after the hash function returns. Native configured root and parent symlink, junction, unknown tag and actual root replacement remain unverified. |
| Media in-root and external symlinks, traversal and pre-open escape | Real symlink fixtures and path/byte assertions, sometimes scheduled by a monkeypatch. They exercise media paths, not the proposed native root adapter. |
| Rename during read and rename/restoration | Real filesystem worker operations. Windows refusal branches check that no move occurred and retry after closure. The case where the OS prevents a mutation does not demonstrate detection after a mutation. |
| Hash mismatch, read failure and cleanup | Existing byte fixtures and fault injection. The V3 report describes injected close failure after actual close, which does not demonstrate recovery from an OS close failure before release. The proposed backend has no native ownership or leak receipt. |

[Root cases](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L2679-L2759) · [Pre-open escape](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L2483-L2523) · [Rename tests](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a50028b1f7e1ec08dc5f0d103ffb6a118254aab5/tests/test_validation_gate.py#L2766-L2882) · [V3 evidence scope](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e3c72f72dbc5347bc789cca8e3f80099751637c9/reports/audits/week6/G2_P2_IMPLEMENTATION_V3_EVIDENCE.md)

CI #124 previously reported successful Ubuntu job `152415898828` and Windows job `152415898102` on `c4ee801a`. It predates this documentation HEAD and the proposed backend. Fresh requests for workflow metadata and code search returned HTTP 403 during the audit. Original JUnit, actual node exit evidence and native filesystem details are `NOT VERIFIED`. [Run #124](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49508229263)

## 9. Final recommended design

Use one root-bound pipeline with platform-specific implementations of the same handle contract. `ApprovedRootBinding` is immutable metadata containing repository identity, the declared component names and per-component identity observations. `_inspect_approved_root(...)` validates the declared chain from the trusted anchor. `_load_approved_root_binding(repo_root)` supplies that binding to Gate. `load_approved_dataset_root(repo_root)` retains the public `Path` result. Direct verifier callers enter the same validation path. `_pin_approved_root(...)` opens and owns the repository and root descriptors, then compares the opened identities with the binding. `_open_bound_media(...)` borrows the root and owns the media handle until the binary stream takes ownership. The hash reads only that stream. Rewalk the chain and compare aliases and media identity at the pre/post boundaries.

Loader rejection stays `DATASET_ROOT_INVALID`. Verifier root rejection stays `INVALID_ROOT`. Preserve `INVALID_PATH`, `FILE_CHANGED_DURING_READ`, `HASH_MISMATCH`, `HASH_MATCH`, `MISSING_FILE` and `UNREADABLE_FILE` for their established cases. Use `BLOCKED_ENVIRONMENT` for runner capability evidence. Cleanup closes each owned resource once, only after any transfer has been accounted for. Preserve the first failure if cleanup also fails. The design changes filesystem verification only. It retains manifest schema and scientific decision rules.

## 10. Acceptance matrix

| ID | Condition | Evidence available | Evidence still required | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| W1 | Windows relative no-follow | Relative API documented | Native one-component open on local NTFS without following reparse objects | Windows engineer | BLOCKED |
| W2 | Windows reparse metadata | `FileAttributeTagInfo` documented | Directory symlink, junction and unknown-tag observations on opened handles | Windows engineer | PARTIAL |
| W3 | Windows root identity | `FileIdInfo` documented | Before/opened handle comparison during root replacement | Windows engineer | BLOCKED |
| W4 | Windows media handle binding | Existing path-based opener | Trace that queried media handle supplies the hashed bytes | Windows engineer | BLOCKED |
| W5 | Handle/FD/stream ownership | CRT contract and historical stream tests | Adapter handoff, failure and leak receipts | Windows engineer | PARTIAL |
| P1 | POSIX component walk | Below-root `dir_fd` source | Native walk from repository anchor through approved root | POSIX engineer | PARTIAL |
| P2 | POSIX root identity | Path identity and FD type checks | Matching opened directory identity against loader binding | POSIX engineer | PARTIAL |
| P3 | Mount policy | `RESOLVE_NO_XDEV` documented | Agreed mount policy and isolated bind-mount evidence if in scope | Security owner | BLOCKED |
| M1 | Internal alias | Committed `HASH_MATCH` assertion | Golden native case against the proposed opener | QA | PARTIAL |
| M2 | External alias | Committed `INVALID_PATH` assertion | Native case showing zero media bytes under the proposed opener | QA | PARTIAL |
| M3 | Intermediate alias | Canonical endpoint check | Actual baseline and approved policy for intermediate hops | Security owner and maintainer | BLOCKED |
| C1 | Native Windows CI | Historical file-symlink probe | NTFS junction, no-follow, capability and ownership artifacts | CI maintainer | NOT_RUN |
| C2 | Native Linux CI | Historical validator workflow | Root binding, rename and symlink artifacts for the proposed change | CI maintainer | NOT_RUN |
| C3 | Cleanup/leak | Existing fault injection | Native handle/FD accounting and post-return access on both backends | QA | PARTIAL |

## 11. Exact evidence required

Windows Server 2022 with local NTFS must show ordinary directory success and no-follow rejection/inspection for directory symlink, junction and unsupported tags. Capture access/share/options, native status, attribute/tag and volume/file ID, ownership transitions and bytes read. For both platforms, retain fixtures and raw JUnit proving zero bytes for rejection before read, rejection of a digest when mutation is found during a read, stable internal alias behavior and descriptor cleanup. Race recordings must state whether the mutation occurred or the OS prevented it. Retain commit, OS/build, filesystem, test node IDs, command and exit code. If mount crossing is within the threat model, include an isolated Linux bind-mount fixture and enforcement evidence. Mocks may cover error injection, but native evidence must establish the filesystem behavior.

## 12. Human and operator actions

The CI maintainer supplies a Windows NTFS runner with directory symlink and junction capability and a Linux runner capable of the approved fixtures. The Windows engineer supplies the native single-component and handle binding evidence. The security owner and maintainer decide the mount policy and document compatibility for intermediate aliases. QA publishes the matching raw JUnit and logs after execution is authorized. The source review did not run tests, start jobs, access field data or change GT, manifests, checkpoints or Gate rules.

## 13. Final disposition

**BLOCKED** until Windows relative no-follow and same-handle identity are demonstrated and the media alias compatibility boundary is agreed and exercised on both platforms.
