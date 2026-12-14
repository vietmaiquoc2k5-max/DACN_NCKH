"""Fail-closed preflight for an explicitly signed, versioned negative cohort.

This module does not select an active cohort or issue a Validation Gate receipt.
Intervals are half-open integer milliseconds on documented source clocks.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Mapping

TARGET_MS = 18_000_000
SIGNERS = ("cohort-data-owner", "cohort-research-coordinator")
SIGN_NAMESPACE = "firewatch-week6-negative-cohort-v1"


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def research_file(root: Path, value: str | Path) -> Path:
    """Resolve an input inside the research root before reading its contents."""
    require(isinstance(value, (str, Path)) and bool(value), "Expected a research file path")
    location = Path(value)
    require(not location.anchor or location.is_absolute(), "Ambiguous research file path")
    require(".." not in location.parts, "Path traversal outside permitted root")
    path = (root / location).resolve()
    require(path.is_relative_to(root) and path.is_file(), "Missing source or source outside permitted root")
    return path


def within(root: Path, relative: str) -> Path:
    require(isinstance(relative, str) and relative and not Path(relative).anchor,
            "Expected a relative evidence path")
    return research_file(root, relative)


def sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def verify_file(root, reference):
    path = within(root, reference["path"])
    require(sha256(reference["sha256"]) and digest(path) == reference["sha256"], "File SHA-256 mismatch")
    return path


def load_verified(root: Path, reference: Mapping[str, str]) -> dict:
    """Parse the exact JSON bytes whose digest is bound to the manifest."""
    body = within(root, reference["path"]).read_bytes()
    require(hashlib.sha256(body).hexdigest() == reference["sha256"], "File SHA-256 mismatch")
    return json.loads(body)


def clock_pair(pair):
    require(isinstance(pair, list) and len(pair) == 2 and
            all(type(v) is int for v in pair) and 0 <= pair[0] < pair[1], "Invalid half-open interval")
    return tuple(pair)


def no_overlaps(entries, description):
    for a, b in zip(entries, entries[1:]):
        require(a[1] <= b[0], description)


def verify_signatures(
    body: bytes,
    allowed_signers: Path,
    pinned_signers_sha: str,
    sigs: Mapping[str, Path],
    ssh_keygen: str = "ssh-keygen",
) -> None:
    """Verify both detached signatures over the same approval bytes."""
    require(sha256(pinned_signers_sha), "Pinned signer-policy SHA-256 is required")
    trust = allowed_signers.read_bytes()
    require(hashlib.sha256(trust).hexdigest() == pinned_signers_sha, "Untrusted signer policy")
    keys = {}
    for line in trust.decode("ascii").splitlines():
        parts = line.split()
        if not parts or parts[0].startswith("#"):
            continue
        require(len(parts) == 3 and parts[0] in SIGNERS and parts[1] == "ssh-ed25519"
                and parts[0] not in keys, "Signer policy must bind one Ed25519 key to each fixed role")
        keys[parts[0]] = parts[2]
    require(set(keys) == set(SIGNERS) and len(set(keys.values())) == len(SIGNERS),
            "Two distinct trusted signing keys are required")
    require(set(sigs) == set(SIGNERS), "Missing approval signature")
    signatures = {signer: Path(sigs[signer]).read_bytes() for signer in SIGNERS}
    require(len(set(signatures.values())) == len(SIGNERS), "Duplicate approval signature")
    with TemporaryDirectory(prefix="firewatch-cohort-signatures-") as scratch:
        policy = Path(scratch) / "allowed_signers"
        policy.write_bytes(trust)
        for signer in SIGNERS:
            signature = Path(scratch) / (signer + ".sig")
            signature.write_bytes(signatures[signer])
            try:
                reply = subprocess.run(
                    [ssh_keygen, "-Y", "verify", "-f", str(policy), "-I", signer,
                     "-n", SIGN_NAMESPACE, "-s", str(signature)],
                    input=body, capture_output=True, timeout=15)
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f"Approval signature verification timed out: {signer}") from exc
            except OSError as exc:
                raise ValueError("Unable to start ssh-keygen for approval signature verification") from exc
            require(reply.returncode == 0, "Approval signature invalid: " + signer)


def validate_review(review, video):
    require(review["video_sha256"] == video["sha256"]
            and review["negative_intervals_ms"] == video["eligible_intervals_ms"],
            "Review does not bind the signed byte identity and intervals")
    require(all(review.get(name) is True for name in (
        "rights_confirmed", "source_identity_confirmed", "split_confirmed", "negative_content_confirmed")),
        "Required human attestation missing")
    reviewers = review.get("independent_reviews", [])
    require(len(reviewers) == 2 and len({str(x.get("reviewer_id","")).strip().casefold() for x in reviewers}) == 2,
            "Two independent content review records are required")
    for entry in reviewers:
        require(isinstance(entry.get("reviewer_id"), str) and entry["reviewer_id"].strip()
                and entry.get("full_video_viewed") is True and entry.get("negative_for_eligible_intervals") is True,
                "Invalid content review")
        reviewed_at = entry.get("reviewed_at")
        reference = entry.get("evidence_ref")
        require(isinstance(reviewed_at, str) and isinstance(reference, str) and reference.strip(),
                "Review timestamp/reference missing")
        stamp = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
        require(stamp.utcoffset() is not None, "Review timestamp must include a UTC offset")


def approved_accounting(manifest_path, approval_path, allowed_signers, pinned_signers_sha, sigs, root,
                        ssh_keygen="ssh-keygen"):
    """Calculate signed preflight totals using caller-supplied trust inputs."""
    root = root.resolve(strict=True)
    raw = research_file(root, manifest_path).read_bytes()
    manifest = json.loads(raw)
    version = manifest["version"]
    require(manifest.get("schema") == "firewatch-negative-cohort/v1"
            and isinstance(version,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}",version)
            and manifest["required_ms"] == TARGET_MS, "Unknown cohort version or FAR threshold")
    approval_bytes = research_file(root, approval_path).read_bytes()
    policy_path = research_file(root, allowed_signers)
    require(isinstance(sigs, Mapping) and set(sigs) == set(SIGNERS), "Missing approval signature")
    signature_paths = {role: research_file(root, value) for role, value in sigs.items()}
    verify_signatures(approval_bytes, policy_path, pinned_signers_sha, signature_paths, ssh_keygen)
    approval = json.loads(approval_bytes)
    require(approval.get("state") == "APPROVED_NEGATIVE_COHORT"
            and approval.get("version") == version
            and approval.get("manifest_sha256") == hashlib.sha256(raw).hexdigest(),
            "Approval must bind the exact cohort manifest and version")

    registry = load_verified(root, manifest["split_registry"])
    require(registry.get("schema") == "firewatch-source-splits/v1", "Unknown split registry schema")
    registry_by_id = {}
    registry_sha = set()
    forbidden = {}
    for row in registry["members"]:
        key = row["video_id"]
        require(isinstance(key, str) and key and key not in registry_by_id and sha256(row["sha256"])
                and isinstance(row["source_id"], str) and bool(row["source_id"].strip())
                and row["split"] in {"TRAIN", "VALIDATION", "TEST", "HELD_OUT"},
                "Invalid split registry member")
        require(row["sha256"] not in registry_sha, "Duplicate clip SHA in split registry")
        registry_sha.add(row["sha256"])
        start,end = clock_pair(row["source_interval_ms"])
        registry_by_id[key] = row
        if row["split"] != "VALIDATION":
            forbidden.setdefault(row["source_id"], []).append((start,end))
    forbidden_sha = {item["sha256"] for item in registry_by_id.values() if item["split"] != "VALIDATION"}
    videos = manifest["videos"]
    reviews = {r["video_id"]:r for r in approval["reviews"]}
    require(len(reviews) == len(approval["reviews"]) == len(videos) and bool(videos),
            "Every clip requires exactly one signed approval")
    used_sha = set()
    used_id = set()
    on_source = {}
    weights = {}
    for video in videos:
        key,sha,source = video["video_id"],video["sha256"],video["source_id"]
        member = registry_by_id.get(key)
        require(member is not None and member["split"] == "VALIDATION"
                and member["sha256"] == sha and member["source_id"] == source
                and video["source_interval_ms"] == member["source_interval_ms"],
                "Unauthorized identity or membership outside Validation")
        require(key in reviews and key not in used_id and sha not in used_sha and sha not in forbidden_sha,
                "Duplicate clip or SHA collision outside Validation")
        used_sha.add(sha)
        used_id.add(key)
        start,end = clock_pair(video["source_interval_ms"])
        require(type(video["duration_ms"]) is int and end-start == video["duration_ms"],
                "Source and decoded duration disagree")
        verify_file(root, {"path":video["path"],"sha256":sha})
        verify_file(root,video["source_provenance"])
        verify_file(root,video["usage_permission"])
        pts = load_verified(root, video["decoded_pts_receipt"])
        require(pts.get("source_sha256") == sha and type(pts.get("duration_ms")) is int
                and pts["duration_ms"] == end-start
                and pts.get("complete") is True and pts.get("timeline_monotonic") is True,
                "Decoded PTS evidence absent or incomplete")
        validate_review(reviews[key],video)
        eligible = [clock_pair(p) for p in video["eligible_intervals_ms"]]
        excluded = [clock_pair(p) for p in video["excluded_intervals_ms"]]
        partition = sorted(eligible + excluded)
        require(partition and partition[0][0] == 0 and partition[-1][1] == end-start
                and all(a[1]==b[0] for a,b in zip(partition,partition[1:])),
                "Intervals must partition the decoded clip without overlap")
        for a,b in eligible:
            absolute=(start+a,start+b)
            require(not any(max(c,absolute[0]) < min(d,absolute[1])
                            for c,d in forbidden.get(source,[])), "Overlap with Train/Test/Held-Out")
            on_source.setdefault(source,[]).append(absolute)
        weights[key] = sum(b-a for a,b in eligible)
    for intervals in on_source.values():
        no_overlaps(sorted(intervals),"Duplicate or overlapping eligible source time")
    milliseconds = sum(weights.values())
    return {"version":version,"manifest_sha256":approval["manifest_sha256"],
            "approval_sha256":hashlib.sha256(approval_bytes).hexdigest(),
            "approved_eligible_ms":milliseconds,"approved_eligible_seconds":milliseconds/1000,
            "required_seconds":TARGET_MS/1000,"shortfall_seconds":max(0,TARGET_MS-milliseconds)/1000,
            "per_video_ms":weights,"per_video_sha256":{row["video_id"]:row["sha256"] for row in videos},
            "signers":list(SIGNERS),"meets_exposure_target":milliseconds>=TARGET_MS,
            "assessment":"SIGNED_NEGATIVE_COHORT_PREFLIGHT_ONLY","gate_activation":"NOT_CHANGED"}


def from_context(root, config):
    return approved_accounting(
        Path(config["manifest"]),Path(config["approval"]),Path(config["allowed_signers"]),
        config["allowed_signers_sha256"],config["signatures"],root)
