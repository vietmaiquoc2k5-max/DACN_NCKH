"""Exercise the quarantine verifier with temporary synthetic signatures."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import shutil
import subprocess

import pytest

from ground_truth_studio.v6_review_staging import NAMESPACE, digest, signed_bytes, verify_pair


@pytest.fixture
def pair(tmp_path):
    ssh = shutil.which("ssh-keygen")
    if not ssh:
        pytest.skip("OpenSSH unavailable")
    now = datetime.now(timezone.utc)
    policy = {
        "schema": NAMESPACE, "expires_at": (now + timedelta(days=1)).isoformat(),
        "protocol_sha256": "a" * 64, "split_manifest_sha256": "b" * 64,
        "checkpoint_sha256": "c" * 64,
        "approved_sources": {"V": {"split": "val", "kind": "negative",
                                    "source_sha256": "d" * 64, "duration_seconds": 60}},
        "reviewers": {},
    }
    statements, keys = [], []
    for name, slot in (("first", "annotator_01"), ("second", "annotator_02")):
        key = tmp_path / name
        subprocess.run([ssh, "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                       check=True, capture_output=True, timeout=15)
        keys.append(key)
        person = "fixture-" + name
        policy["reviewers"][name] = {"person_id": person, "slot": slot, "revoked": False,
             "public_key": " ".join(key.with_suffix(".pub").read_text().split()[:2])}
        statements.append({"schema": NAMESPACE, "video_id": "V", "source_sha256": "d" * 64,
             "review_id": name, "revision": 3, "slot": slot, "reviewer_id": name, "person_id": person,
             "submitted_at": now.isoformat(), "payload": {"decision": "VERIFIED_NEGATIVE",
                 "events": [], "uncertain_intervals": [], "evidence_ref": "fixture",
                 "attest_full_view": True, "attest_independent": True}})
    pin = digest(policy)
    signatures = [
        subprocess.run([ssh, "-Y", "sign", "-f", str(key), "-n", NAMESPACE],
                       input=signed_bytes(statement, pin), capture_output=True, check=True, timeout=15).stdout
        for statement, key in zip(statements, keys)
    ]
    heads = {("V", x["slot"]): (x["review_id"], x["revision"]) for x in statements}
    return statements, signatures, dict(policy=policy, trusted_policy_sha256=pin, current_heads=heads), keys


def test_valid_pair_remains_quarantined(pair):
    (a, b), (sa, sb), options, _ = pair
    receipt = verify_pair(a, sa, b, sb, **options)
    assert receipt["status"] == "EXACT_AGREEMENT_PENDING_APPROVAL"
    assert receipt["scientific_acceptance"] is False
    assert receipt["admissible_exposure_seconds"] is None


@pytest.mark.parametrize("change,reason", [
    ("tamper", "signature"), ("identity", "distinct"), ("revision", "authoritative head"),
    ("source", "source identity"), ("attestation", "incomplete"),
    ("scope", "validation scope"), ("revocation", "revoked"), ("trust_pin", "trusted pin"),
])
def test_pair_fails_closed(pair, change, reason):
    (a, b), (sa, sb), options, _ = pair
    b = deepcopy(b)
    if change == "tamper":
        b["payload"]["evidence_ref"] = "changed after signing"
    elif change == "identity":
        b["person_id"] = a["person_id"]
    elif change == "revision":
        b["revision"] += 1
    elif change == "source":
        b["source_sha256"] = "e" * 64
    elif change == "attestation":
        b["payload"]["attest_independent"] = False
    elif change == "scope":
        options["policy"]["approved_sources"]["V"]["split"] = "test"
        options["trusted_policy_sha256"] = digest(options["policy"])
    elif change == "revocation":
        options["policy"]["reviewers"]["second"]["revoked"] = True
        options["trusted_policy_sha256"] = digest(options["policy"])
    else:
        options["trusted_policy_sha256"] = "f" * 64
    with pytest.raises(ValueError, match=reason):
        verify_pair(a, sa, b, sb, **options)


def test_signed_semantic_disagreement_requires_human_adjudication(pair):
    (a, b), (sa, _), options, keys = pair
    b["payload"]["decision"] = "UNCERTAIN"
    sb = subprocess.run([shutil.which("ssh-keygen"), "-Y", "sign", "-f", str(keys[1]), "-n", NAMESPACE],
                        input=signed_bytes(b, options["trusted_policy_sha256"]),
                        capture_output=True, check=True, timeout=15).stdout
    result = verify_pair(a, sa, b, sb, **options)
    assert result["status"] == "NEEDS_HUMAN_ADJUDICATION"
