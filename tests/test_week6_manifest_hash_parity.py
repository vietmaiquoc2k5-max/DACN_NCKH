"""Deterministic tests for Week 6 manifest SHA-256 raw-byte contract & parity audit.

Verifies that:
1. sha256_file() hashes raw bytes (LF and CRLF produce distinct hashes per week6_protocol.yaml v1).
2. Real content mismatches are strictly detected (fail-closed).
3. Missing manifest files raise FileNotFoundError (never silently ignored).
4. Verification reads files read-only without mutating protocol or manifest bytes.
5. Current repo manifests have zero semantic content drift between working tree and Git HEAD blob.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.run_week6_ablation import sha256_file


def _verify_manifest_raw_bytes(manifest_path: Path, expected_sha256: str) -> str:
    """Fail-closed raw-byte SHA-256 verifier matching week6_protocol.yaml v1."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Required manifest missing: {manifest_path}")
    actual = sha256_file(manifest_path)
    if actual != expected_sha256:
        raise ValueError(
            f"Manifest SHA-256 mismatch for {manifest_path.name}: "
            f"expected={expected_sha256}, actual={actual}"
        )
    return actual


class TestManifestHashParityContract:
    """Prove raw-byte protocol semantics, mismatch detection, and non-mutation."""

    def test_lf_and_crlf_produce_distinct_raw_byte_digests(self, tmp_path: Path):
        lf_bytes = b'{"status": "ok",\n "count": 1}\n'
        crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")

        lf_file = tmp_path / "manifest_lf.json"
        crlf_file = tmp_path / "manifest_crlf.json"
        lf_file.write_bytes(lf_bytes)
        crlf_file.write_bytes(crlf_bytes)

        lf_sha = sha256_file(lf_file)
        crlf_sha = sha256_file(crlf_file)

        assert lf_sha == hashlib.sha256(lf_bytes).hexdigest()
        assert crlf_sha == hashlib.sha256(crlf_bytes).hexdigest()
        assert lf_sha != crlf_sha

        # Protocol v1 raw-byte check MUST NOT silently normalize LF to match CRLF hash
        assert _verify_manifest_raw_bytes(crlf_file, crlf_sha) == crlf_sha
        with pytest.raises(ValueError, match="Manifest SHA-256 mismatch"):
            _verify_manifest_raw_bytes(lf_file, crlf_sha)

    def test_real_content_mismatch_is_detected(self, tmp_path: Path):
        manifest = tmp_path / "manifest.json"
        original = b'{"video_count": 79}\r\n'
        manifest.write_bytes(original)
        expected = hashlib.sha256(original).hexdigest()

        assert _verify_manifest_raw_bytes(manifest, expected) == expected

        # Mutate 1 byte of content
        manifest.write_bytes(b'{"video_count": 78}\r\n')
        with pytest.raises(ValueError, match="Manifest SHA-256 mismatch"):
            _verify_manifest_raw_bytes(manifest, expected)

    def test_missing_manifest_fails_closed(self, tmp_path: Path):
        missing = tmp_path / "does_not_exist.json"
        with pytest.raises(FileNotFoundError, match="Required manifest missing"):
            _verify_manifest_raw_bytes(missing, "0" * 64)

    def test_verification_never_mutates_protocol_or_manifests(self):
        protocol_path = ROOT / "configs/experiments/week6_protocol.yaml"
        protocol_before = sha256_file(protocol_path)
        cfg = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))

        for _key, meta in cfg["manifests"].items():
            mpath = ROOT / meta["path"]
            before = sha256_file(mpath)
            # Re-hash without writing
            after = sha256_file(mpath)
            assert before == after

        assert sha256_file(protocol_path) == protocol_before

    def test_repo_manifests_have_zero_semantic_drift_vs_git_head(self):
        """Confirm disk manifests and Git HEAD blobs carry identical JSON content."""
        protocol_path = ROOT / "configs/experiments/week6_protocol.yaml"
        cfg = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))

        for key, meta in cfg["manifests"].items():
            rel = meta["path"]
            disk_bytes = (ROOT / rel).read_bytes()
            proc = subprocess.run(
                ["git", "show", f"HEAD:{rel}"],
                cwd=ROOT,
                capture_output=True,
                check=True,
            )
            blob_bytes = proc.stdout

            # LF-normalized bytes must match 100% (proving zero content drift)
            assert disk_bytes.replace(b"\r\n", b"\n") == blob_bytes.replace(b"\r\n", b"\n"), (
                f"Content drift detected between disk and HEAD blob for {rel}"
            )

            # Parsed semantic objects must match 100%
            if rel.endswith(".jsonl"):
                disk_obj = [json.loads(line) for line in disk_bytes.decode("utf-8").splitlines() if line.strip()]
                blob_obj = [json.loads(line) for line in blob_bytes.decode("utf-8").splitlines() if line.strip()]
            else:
                disk_obj = json.loads(disk_bytes.decode("utf-8"))
                blob_obj = json.loads(blob_bytes.decode("utf-8"))
            assert disk_obj == blob_obj, f"Semantic JSON drift detected for {key} ({rel})"

            # events.jsonl is pinned with -text in .gitattributes so its raw Git blob MUST match protocol
            if key == "ground_truth_events":
                assert hashlib.sha256(blob_bytes).hexdigest() == meta["sha256"]
