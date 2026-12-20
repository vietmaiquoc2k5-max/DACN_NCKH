"""Scientific acceptance against independently pinned, owner-approved inputs."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from src.trust_verifier import SHA256_RE, TrustVerifier

SCOPE_SCHEMA = "firewatch-scientific-scope-v1"
EVENTS = frozenset({"VAL_POS_07_FIRE", "VAL_POS_08_FIRE", "VAL_POS_08_SMOKE",
                    "VAL_POS_17_SMOKE", "VAL_POS_18_SMOKE"})


class ScopeError(ValueError):
    """A scope pin, artifact or submitted receipt did not validate."""


def require(condition, code):
    if not condition:
        raise ScopeError(code)


def digest_file(path):
    with Path(path).open("rb") as stream:
        h = hashlib.sha256()
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(data)
        return h.hexdigest()


def pinned_json(path, pin, code):
    data = Path(path).read_bytes()
    require(isinstance(pin, str) and SHA256_RE.fullmatch(pin)
            and hashlib.sha256(data).hexdigest() == pin, code)
    value = json.loads(data.decode("utf-8-sig"))
    require(isinstance(value, dict), code)
    return value


def verified(result):
    require(result.valid, result.code)
    return result.details


def timeline(path, sha256, source):
    data = pinned_json(path, sha256, "NATIVE_TIMELINE_PIN_MISMATCH")
    require(data["source_sha256"] == source, "NATIVE_TIMELINE_SOURCE_MISMATCH")
    ticks, end = data["frame_pts"], data["end_pts"]
    num, den = data["time_base"]
    require(type(num) is int and type(den) is int and num > 0 and den > 0
            and isinstance(ticks, list) and ticks and all(type(t) is int for t in ticks)
            and all(a < b for a, b in zip(ticks, ticks[1:]))
            and type(end) is int and end > ticks[-1], "INVALID_NATIVE_TIMELINE")
    return set(ticks), end, Fraction(num, den)


def windows(rows, clock):
    require(isinstance(rows, list) and rows, "INVALID_NATIVE_INTERVALS")
    ticks, last, _ = clock
    for pair in rows:
        require(isinstance(pair, list) and len(pair) == 2
                and all(type(t) is int for t in pair)
                and pair[0] in ticks and (pair[1] in ticks or pair[1] == last)
                and pair[0] < pair[1], "INVALID_NATIVE_INTERVALS")
    merged = []
    for start, end in sorted(rows):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(end, merged[-1][1])
        else:
            merged.append([start, end])
    return merged


def contained(inner, outer):
    return all(any(start <= a and b <= end for start, end in outer) for a, b in inner)


def pair_claims(verifier, item, identity, clock, now, expected):
    a, b = item["reviewer_a_receipt"], item["reviewer_b_receipt"]
    verified(verifier.verify_reviewer_independence(a, b, now_utc=now))
    claims = []
    for receipt, slot in ((a, "annotator_01"), (b, "annotator_02")):
        p = receipt["payload"]
        require(all(p.get(k) == v for k, v in identity.items()) and p.get("blind_attestation") is True
                and p.get("full_view_attestation") is True
                and p.get("reviewer_actor_id") == receipt["actor_id"] and p.get("reviewer_slot") == slot
                and isinstance(p.get("review_statement_sha256"), str)
                and SHA256_RE.fullmatch(p["review_statement_sha256"])
                and isinstance(p.get("review_id"), str) and p["review_id"].strip()
                and type(p.get("revision")) is int and p["revision"] >= 0, "REVIEW_SCOPE_MISMATCH")
        claims.append((p["decision"], windows(p["intervals_pts"], clock)))
    require(a["payload"]["review_id"] != b["payload"]["review_id"], "DUPLICATE_REVIEW_ID")
    if claims[0] != claims[1]:
        adj = item["adjudication_receipt"]
        verified(verifier.verify_adjudication_receipt(adj, a, b, now_utc=now))
        p = adj["payload"]
        require(all(p.get(k) == v for k, v in identity.items()), "ADJUDICATION_SCOPE_MISMATCH")
        decision, intervals = p["decision"], windows(p["intervals_pts"], clock)
        require(any(decision == d for d, _ in claims)
                and all(contained(intervals, bounds) for _, bounds in claims),
                "ADJUDICATION_OUTSIDE_REVIEW_COVERAGE")
    else:
        decision, intervals = claims[0]
    require(decision == expected, "REVIEW_DECISION_MISMATCH")
    return intervals


def evaluate_bound_scope(trust_root_path, bundle_path, *, scope_path, scope_sha256, trust_root_sha256,
                         artifact_paths, production_mode, required_positive_events,
                         required_exposure_sec, now_utc, expected_split="validation"):
    """The caller supplies the pins and paths through trusted operator configuration."""
    from src.official_event_evidence import EVIDENCE_SCOPE, POLICY_ARTIFACT, verify_official_pair, verify_policy

    stage = "AUTHORITATIVE_SCIENTIFIC_SCOPE_NOT_BOUND"
    try:
        require(all(v is not None for v in (trust_root_path, bundle_path, scope_path, artifact_paths)), stage)
        root = pinned_json(trust_root_path, trust_root_sha256, "TRUST_ROOT_PIN_MISMATCH")
        verifier = TrustVerifier(root, production_mode=production_mode)
        require(verifier.is_provisioned, "TRUST_VERIFIER_NOT_PROVISIONED")
        public_keys = {entry["_public_key"].public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
                       for entry in verifier.keys.values()}
        require(len(public_keys) == len(verifier.keys), "DUPLICATE_TRUST_PUBLIC_KEY")
        envelope = pinned_json(scope_path, scope_sha256, "SCIENTIFIC_SCOPE_PIN_MISMATCH")
        verified(verifier.verify_signed_receipt(envelope, allowed_roles=("project_owner",), now_utc=now_utc))
        scope = envelope["payload"]
        is_test = expected_split == "test"
        require(expected_split in {"validation", "test"}
                and (scope["schema"] == SCOPE_SCHEMA or (not is_test and scope["schema"] == EVIDENCE_SCOPE))
                and scope["trust_root_sha256"] == trust_root_sha256
                and scope["split"] == expected_split, "SCIENTIFIC_SCOPE_INVALID")
        stage = "SIGNED_EVIDENCE_BUNDLE_INVALID"
        bundle = json.loads(Path(bundle_path).read_text(encoding="utf-8-sig"))
        require(isinstance(bundle, dict) and bundle.get("scope_payload_sha256") == envelope["payload_sha256"]
                and "expected_permit_scope" not in bundle, "BUNDLE_SCOPE_MISMATCH")
        events, negative, media = (scope[key] for key in ("positive_events","negative_cohort","media"))
        require(isinstance(events, dict) and isinstance(negative, dict) and isinstance(media, dict)
                and len(events) >= required_positive_events
                and (is_test or not production_mode or set(events) == EVENTS), "POSITIVE_COHORT_SCOPE_MISMATCH")
        positive_rows, negative_rows = bundle["positive_reviews"], bundle["negative_reviews"]
        require(isinstance(positive_rows, dict) and set(positive_rows) == set(events)
                and isinstance(negative_rows, dict) and (is_test or negative) and set(negative_rows) == set(negative),
                "REVIEW_COHORT_MISMATCH")
        require(isinstance(bundle["canonical_sources"], dict)
                and set(bundle["canonical_sources"]) == set(media), "CANONICAL_COHORT_MISMATCH")
        require(set(media) == set(negative) | {p["video_id"] for p in events.values()}
                and not (set(negative) & {p["video_id"] for p in events.values()}), "MEDIA_COHORT_MISMATCH")
        artifacts = scope["artifacts"]
        require(isinstance(artifacts, dict) and {"dataset_manifest", "experiment_config", "checkpoint:m0",
                                              "checkpoint:strategy_c"} <= set(artifacts),
                "EXPERIMENT_ARTIFACTS_MISSING")
        official_events = {name for name, info in events.items()
                           if "official_evidence_sha256" in info or "official_statement_sha256" in info}
        require((scope["schema"] == EVIDENCE_SCOPE) == bool(official_events)
                and all(("official_event_evidence" in positive_rows[name]) == (name in official_events)
                        for name in events), "OFFICIAL_EVENT_SCOPE_VERSION_MISMATCH")
        def verify_scoped_permit():
            permit = bundle["phase3_permit"]
            details = verified(verifier.verify_permit(permit,
                expected_operation="phase3_independent_test" if is_test else "phase3_evaluation",
                expected_checkpoint_sha256=artifacts["checkpoint:strategy_c"],
                expected_dataset_sha256=artifacts["dataset_manifest"], expected_config_sha256=artifacts["experiment_config"],
                now_utc=now_utc))
            require(permit["payload"].get("scope_payload_sha256") == envelope["payload_sha256"]
                    and permit["payload"].get("split") == expected_split, "PERMIT_SCIENTIFIC_SCOPE_MISMATCH")
            return details

        if is_test:
            stage = "PHASE3_PERMIT_INVALID"
            details = verify_scoped_permit()
        expected = dict(artifacts)
        expected.update({f"source:{video}": info["source_sha256"] for video, info in media.items()})
        expected.update({f"timeline:{video}": info["timeline_sha256"] for video, info in media.items()})
        require(set(artifact_paths) == set(expected), "ARTIFACT_PATH_SET_MISMATCH")
        stage = "ARTIFACT_READ_FAILED"
        clocks = {}
        for name, pin in expected.items():
            require(isinstance(pin, str) and SHA256_RE.fullmatch(pin), "ARTIFACT_PIN_INVALID")
            if not name.startswith("timeline:"):
                require(digest_file(artifact_paths[name]) == pin, "ARTIFACT_PIN_MISMATCH:" + name)
        if official_events:
            policy = verify_policy(verifier, pinned_json(artifact_paths[POLICY_ARTIFACT],
                artifacts[POLICY_ARTIFACT], "OFFICIAL_EVENT_POLICY_PIN_MISMATCH"), trust_root_sha256, now_utc)
            require(official_events <= set(policy["event_adjudicators"]), "OFFICIAL_EVENT_POLICY_SCOPE_MISMATCH")
        for video, info in media.items():
            clock = timeline(artifact_paths[f"timeline:{video}"], info["timeline_sha256"], info["source_sha256"])
            clocks[video] = clock
            canonical = bundle["canonical_sources"][video]
            verified(verifier.verify_canonical_source_receipt(canonical, expected_video_id=video,
                      expected_source_sha256=info["source_sha256"], now_utc=now_utc))
            p = canonical["payload"]
            require(p.get("timeline_sha256") == info["timeline_sha256"] and p.get("split") == expected_split
                    and p.get("privacy_cleared") is True, "CANONICAL_TIMELINE_OR_PRIVACY_UNVERIFIED")

        def identity(video):
            return {"video_id": video, "source_sha256": media[video]["source_sha256"],
                    "timeline_sha256": media[video]["timeline_sha256"],
                    "scope_payload_sha256": envelope["payload_sha256"]}

        stage = "REVIEW_EVIDENCE_INVALID"
        for event, info in events.items():
            video = info["video_id"]
            clock = clocks[video]
            require(info["label"] in {"FIRE", "SMOKE"}, "POSITIVE_LABEL_INVALID")
            claim_identity = {**identity(video), "event_id": event}
            if event in official_events:
                require(positive_rows[event]["official_event_evidence"]["policy_sha256"] == artifacts[POLICY_ARTIFACT],
                        "OFFICIAL_EVENT_RECORD_POLICY_MISMATCH")
                reviewed = verify_official_pair(verifier, policy, positive_rows[event], info,
                                               claim_identity, clock, now_utc)
            else:
                reviewed = pair_claims(verifier, positive_rows[event], claim_identity, clock, now_utc, info["label"])
            require(reviewed == windows(info["intervals_pts"], clock), "POSITIVE_BOUNDARY_MISMATCH")
        groups = set()
        sources = {media[info["video_id"]]["source_sha256"] for info in events.values()}
        seconds = Fraction()
        accepted_windows = {}
        for video, info in negative.items():
            group = info["physical_source_group"]
            source = media[video]["source_sha256"]
            require(isinstance(group, str) and group.strip() and group not in groups and source not in sources
                    and info.get("split_isolated") is True, "NEGATIVE_SOURCE_OVERLAP_OR_UNVERIFIED")
            groups.add(group)
            sources.add(source)
            clock = clocks[video]
            reviewed = pair_claims(verifier, negative_rows[video], {**identity(video), "event_id": None},
                                   clock, now_utc, "VERIFIED_NEGATIVE")
            require(contained(reviewed, windows(info["eligible_windows_pts"], clock)),
                    "NEGATIVE_EXPOSURE_OUTSIDE_COHORT_WINDOWS")
            accepted_windows[video] = reviewed
            seconds += sum((end - start) * clock[2] for start, end in reviewed)
        threshold = max(18000 if production_mode and not is_test else 0, required_exposure_sec)
        require(seconds >= Fraction(str(threshold)), "EXPOSURE_BELOW_TARGET")
        if not is_test:
            stage = "PHASE3_PERMIT_INVALID"
            details = verify_scoped_permit()
    except ScopeError as error:
        blocker = str(error)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        blocker = stage
    else:
        return {"status": "PASSED", "validation_gate_status": "PASSED", "phase_3_eligible": True,
                "trust_verification_status": "VERIFIED", "blockers": [],
                "scope_payload_sha256": envelope["payload_sha256"], "permit_id": details["permit_id"],
                "artifact_sha256": dict(artifacts),
                "positive_events": events, "negative_windows_pts": accepted_windows,
                "canonical_media": media,
                "verified_positive_events": len(events), "admissible_negative_exposure_sec": float(seconds)}
    return {"status": "BLOCKED", "validation_gate_status": "BLOCKED", "phase_3_eligible": False,
            "trust_verification_status": "BLOCKED_BY_VERIFIER", "blockers": [blocker],
            "verified_positive_events": 0, "admissible_negative_exposure_sec": 0.0}

