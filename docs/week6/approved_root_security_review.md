# Approved media root security review

**Disposition: READY FOR IMPLEMENTATION on Week 6.** The approved-root policy fails at source level. The finding and the proposed Windows handle binding have not been verified by running new tests. This report records a patch proposal.

## Source identity

| GitHub ref | Audited SHA |
| --- | --- |
| `week6/technical-closure-20261208` | `c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364` |
| `main` | `cdb403f8a04036c33702c6ac0b8f73de0d707e0b` |
| Merge base | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |

Week 6 was 85 commits ahead of `main` and 21 behind. The validator, its tests, the CI workflow and negative ingestion module on `main` had the same blobs as the merge base. Their Week 6 versions differ. The ingestion configuration was identical at both audited heads. [GitHub comparison](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/compare/cdb403f8a04036c33702c6ac0b8f73de0d707e0b...c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364)

## Finding and impact

`load_approved_dataset_root()` reads `storage.negative_videos_dir` and rejects absolute paths and `..`. It resolves the remaining path before testing repository containment and directory type. `verify_media_sha256()` likewise resolves its `approved_root` before calling the `lstat`-based identity check. A symlink or junction at the declared root or at a component beneath the repo can resolve to an ordinary directory inside the repository. The later checks then see the destination directory. [Loader](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/scripts/validate_week6_gate.py#L88-L127) · [Verifier](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/scripts/validate_week6_gate.py#L368-L378)

Proposed severity is **Medium**. An internal alias can change which directory is verified under a declared root. The static containment check rejects a canonical destination outside the repository, and the media digest must still match. No external read, successful payload substitution or scientific impact was verified. POSIX opens the canonical root by full path with `O_DIRECTORY` and `O_NOFOLLOW`, then uses `dir_fd` below it. It checks the root descriptor type without comparing its identity to the earlier root observation. Windows checks canonical paths with `lstat`, opens by path, and verifies the media descriptor with `fstat`. This leaves a gap between checking a path and opening it. Continuous containment depends on verified filesystem isolation or control of write and rename permissions. [Open and hash flow](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/scripts/validate_week6_gate.py#L193-L309) · [Pre-read and post-read checks](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/scripts/validate_week6_gate.py#L419-L483) · [Trust policy threat model](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/reports/audits/week6/TRUST_POLICY_V1_THREAT_MODEL.md)

## Comparison with main

The main Gate hashes by path and falls back to a list of media directories that includes `datasets/test_videos`. When manifest hash checks succeed and no media file is found, that branch can set `sha_match=True`. The inspected ingestion and snapshot helpers do not bind Gate media to an approved directory handle. Binding a new helper to main therefore requires a separate review of its missing-file and fallback behavior. Scope the initial patch to Week 6's verifier and associated tests. Review changes to the validator, its test suite and CI workflow independently before any future branch integration. [Main Gate lookup](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cdb403f8a04036c33702c6ac0b8f73de0d707e0b/scripts/validate_week6_gate.py#L152-L163) · [Main hash decision](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cdb403f8a04036c33702c6ac0b8f73de0d707e0b/scripts/validate_week6_gate.py#L451-L477)

## Proposed patch

1. Anchor at the verified repository directory. Preserve the declared path and check every component from the repository to the approved root before canonicalizing. Reject links, reparse points and components that are not directories. Retain both containment and verified identity. Pass the binding from loader to verifier and apply the same policy to direct verifier callers.
2. On POSIX, open each root component relative to its parent descriptor with `O_DIRECTORY` and `O_NOFOLLOW`. Compare `fstat` identity from the opened directory with the verified identity. Hold the approved root descriptor while opening media beneath it.
3. On Windows, validate a native directory-handle backend that inspects the reparse point itself and checks volume and file identity. Bind media opening to the validated directory. If the backend cannot establish that binding, return `INVALID_ROOT` before reading. A successful `lstat` followed by an independent path-based `os.open` cannot establish the binding.
4. Preserve `DATASET_ROOT_INVALID` for an invalid configured root and `INVALID_ROOT` for an invalid verifier root. Preserve current media symlink behavior, traversal rejection, file error mapping, SHA-256, cleanup and scientific logic. Keep root and media descriptor ownership explicit on all error paths.

This illustrative diff shows the call sites. The proposed helper and stream binding still require implementation and platform review.

```diff
--- a/scripts/validate_week6_gate.py
+++ b/scripts/validate_week6_gate.py
@@ -117,4 +117,4 @@
     try:
-        root = (resolved_repo / configured).resolve(strict=True)
+        root = _validate_declared_root(resolved_repo, resolved_repo / configured).path
         root.relative_to(resolved_repo)
         is_dir = root.is_dir()
@@ -372,5 +372,5 @@
     try:
         resolved_repo = repo_root.resolve(strict=True)
-        root = approved_root.resolve(strict=True)
-        root.relative_to(resolved_repo)
-        root_identity = _approved_media_root_identity(root)
+        binding = _validate_declared_root(resolved_repo, approved_root)
+        root = binding.path
+        root_identity = binding.identity
@@ -422,3 +422,3 @@
     try:
-        with _media_stream_for_hashing(resolved, root) as stream:
+        with _media_stream_for_hashing(resolved, root, root_binding=binding) as stream:
             before = os.fstat(stream.fileno())
```

## Linux and Windows test matrix

Use synthetic media. For a verifier rejection before hashing, assert zero bytes read, no digest and the expected error. For root tests, the loader's error is `DATASET_ROOT_INVALID` and the verifier's error is `INVALID_ROOT`.

| Fixture or operation | Expected result | Reading allowed |
| --- | --- | --- |
| Root symlink with an in-repository destination | Loader and direct verifier reject the alias | No |
| Root symlink with a destination outside the repository | Both reject a relative config entry that reaches it | No |
| Symlink at a root ancestor under the repository | Both reject the intermediate alias | No |
| Ordinary directory chain and matching media digest | Loader accepts and verifier returns `HASH_MATCH` | Yes |
| Root identity changes before open | Verifier rejects the mismatch on the opened handle | No |
| Root identity changes after open and before hashing | Verifier rejects at the pre-read check | No |
| Root identity changes after the first chunk | Verifier returns `INVALID_ROOT` and discards the digest | Until detection |
| Media symlink with a stable target inside the approved root | Verifier preserves `HASH_MATCH` | Yes |
| Media symlink with an external target | Verifier returns `INVALID_PATH` | No |
| Media traversal path containing `..` | Verifier returns `INVALID_PATH` | No |
| Native Windows junction and Linux directory symlink at root or ancestor | Both reject the directory alias | No |
| Failure during open, validation, read or cleanup | Preserve error precedence, close owned handles and verify handle counts or post-return file operations | By failure stage |

Record missing native capabilities as `BLOCKED_ENVIRONMENT` with the OS error. If Windows denies a directory mutation while a handle is held, verify the directory stayed intact and retry after closure. Record that result as OS denial. Retain a separate case for detecting a mutation that actually took place. Existing tests cover media symlinks, rename and mocked root identity. The current Windows symlink preflight creates a temporary file symlink rather than a configured-root junction. [Existing root tests](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/tests/test_validation_gate.py#L2679-L2759) · [CI preflight](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/c4ee801a5773f1ba4a70fe931d9fb8e7a9f5b364/.github/workflows/ci.yml#L110-L143)

## Acceptance evidence

CI #124 completed successfully on Ubuntu and Windows at the audited Week 6 SHA. Exact per-node outcomes and deselection counts from original runner logs or JUnit remain unverified. Before accepting an implementation, record baseline and post-change evidence for the native cases on both platforms, retain runner commands, exit codes and JUnit, and verify that the new cases are included in the selected suite. Require zero bytes read for pre-read rejection cases and regressions for handle cleanup, hash integrity and media symlink behavior. Review the diff for scope and preserve GT, split, cohort, event matching and Scientific Gate. [CI #124](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/49508229263)
