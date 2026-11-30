import hashlib
import json
import shutil
import subprocess

import pytest

from src.week6_cohort import SIGNERS, SIGN_NAMESPACE, TARGET_MS, approved_accounting


def save(path, doc):
    path.write_text(json.dumps(doc),encoding="utf-8")
    return ref(path)


def ref(path):
    return {"path":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.fixture
def signed(tmp_path):
    ssh_keygen = shutil.which("ssh-keygen")
    if not ssh_keygen:
        pytest.skip("OpenSSH ssh-keygen required for cohort signature integration")
    root=tmp_path
    keys={}
    lines=[]
    for name in SIGNERS:
        key=root/name
        subprocess.run([ssh_keygen,"-q","-t","ed25519","-N","","-f",str(key)],
                       capture_output=True,check=True,timeout=15)
        keys[name]=key
        lines.append(name+" "+" ".join(key.with_suffix(".pub").read_text().split()[:2]))
    allowed=root/"trusted_keys"
    allowed.write_text("\n".join(lines)+"\n",encoding="ascii")
    proof=root/"provenance.json"
    proof.write_text('{"fixture":"SYNTHETIC_ONLY"}',encoding="utf-8")
    videos,review,members=[],[],[]
    for label,start,duration in [("A",0,10_000_000),("B",10_000_000,8_010_000)]:
        clip=root/(label+".mp4")
        clip.write_bytes(("synthetic-"+label).encode())
        identity={"video_id":label,"sha256":ref(clip)["sha256"],"source_id":"synthetic-clock",
                  "split":"VALIDATION","source_interval_ms":[start,start+duration]}
        pts=save(root/(label+".pts.json"),{"source_sha256":identity["sha256"],"duration_ms":duration,
                                         "complete":True,"timeline_monotonic":True})
        members.append(identity)
        included=[0,duration-10000] if label=="B" else [0,duration]
        videos.append({**identity,"path":clip.name,"source_provenance":ref(proof),"usage_permission":ref(proof),
                       "decoded_pts_receipt":pts,"duration_ms":duration,"eligible_intervals_ms":[included],
                       "excluded_intervals_ms":[[included[1],duration]] if label=="B" else []})
        review.append({"video_id":label,"video_sha256":identity["sha256"],"negative_intervals_ms":[included],
            "rights_confirmed":True,"source_identity_confirmed":True,"split_confirmed":True,"negative_content_confirmed":True,
            "independent_reviews":[{"reviewer_id":n,"full_video_viewed":True,"negative_for_eligible_intervals":True,
                                    "reviewed_at":"2026-11-29T12:00:00Z","evidence_ref":"SYNTHETIC"} for n in ("a","b")]})

    def assemble(mutate=None):
        if mutate:
            mutate(videos,review,members)
        registry=save(root/"registry.json",{"schema":"firewatch-source-splits/v1","members":members})
        manifest=root/"manifest.json"
        m=save(manifest,{"schema":"firewatch-negative-cohort/v1","version":"synthetic-1","required_ms":TARGET_MS,
               "videos":videos,"split_registry":registry})
        approval=root/"approval.json"
        save(approval,{"state":"APPROVED_NEGATIVE_COHORT","version":"synthetic-1","manifest_sha256":m["sha256"],"reviews":review})
        signatures={}
        for name,key in keys.items():
            reply=subprocess.run([ssh_keygen,"-Y","sign","-f",str(key),"-n",SIGN_NAMESPACE],input=approval.read_bytes(),
                                 capture_output=True,check=True,timeout=15)
            sig=root/(name+".sig")
            sig.write_bytes(reply.stdout)
            signatures[name]=sig
        return manifest,approval,allowed,ref(allowed)["sha256"],signatures,root
    return assemble


def test_exact_exposure_and_excluded_intervals(signed):
    stats=approved_accounting(*signed())
    assert stats["approved_eligible_ms"]==TARGET_MS and stats["meets_exposure_target"]
    assert stats["per_video_ms"]=={"A":10_000_000,"B":8_000_000}
    assert stats["gate_activation"]=="NOT_CHANGED"


def test_unsigned_and_modified_manifest_rejected(signed):
    a=list(signed())
    with pytest.raises(ValueError,match="Missing approval signature"):
        approved_accounting(*a[:4],{},a[-1])
    a[0].write_bytes(a[0].read_bytes()+b" ")
    with pytest.raises(ValueError,match="exact cohort manifest"):
        approved_accounting(*a)


def test_time_overlap_with_test_is_rejected(signed):
    def edit(videos, reviews, members):
        members.append({"video_id":"test","source_id":videos[0]["source_id"],"split":"TEST",
                        "source_interval_ms":[500,750],"sha256":"a"*64})
    with pytest.raises(ValueError,match="Overlap with Train/Test/Held-Out"):
        approved_accounting(*signed(edit))


def test_duplicate_source_seconds_rejected(signed):
    def edit(videos, reviews, members):
        for row in (videos[1],members[1]):
            row["source_interval_ms"]=[9_000_000,17_010_000]
    with pytest.raises(ValueError,match="Duplicate or overlapping eligible source time"):
        approved_accounting(*signed(edit))


def test_wrong_id_and_duplicate_hash_are_rejected(signed):
    def edit(videos, reviews, members):
        members[1]["sha256"]=videos[1]["sha256"]=videos[0]["sha256"]
        reviews[1]["video_sha256"]=videos[0]["sha256"]
    with pytest.raises(ValueError,match="Duplicate clip"):
        approved_accounting(*signed(edit))

def test_id_missing_from_registry_is_rejected(signed):
    def edit(videos, reviews, members):
        members.pop()
    with pytest.raises(ValueError,match="Unauthorized identity"):
        approved_accounting(*signed(edit))


def test_signed_approval_bytes_cannot_be_changed(signed):
    args = signed()
    args[1].write_bytes(args[1].read_bytes() + b" ")
    with pytest.raises(ValueError, match="Approval signature invalid"):
        approved_accounting(*args)


def test_wrong_role_and_reused_signature_are_rejected(signed):
    args = signed()
    signatures = args[4]
    first, second = (signatures[role] for role in SIGNERS)
    with pytest.raises(ValueError, match="Approval signature invalid"):
        approved_accounting(*args[:4], dict(zip(SIGNERS, (second, first))), args[-1])
    with pytest.raises(ValueError, match="Duplicate approval signature"):
        approved_accounting(*args[:4], dict.fromkeys(SIGNERS, first), args[-1])


def test_signer_policy_hash_and_fixed_roles_are_enforced(signed):
    args = signed()
    policy = args[2]
    policy.write_bytes(policy.read_bytes().replace(SIGNERS[0].encode(), b"unknown-role"))
    with pytest.raises(ValueError, match="Untrusted signer policy"):
        approved_accounting(*args)
    with pytest.raises(ValueError, match="one Ed25519 key to each fixed role"):
        approved_accounting(*args[:3], ref(policy)["sha256"], *args[4:])


def test_missing_binary_and_signature_timeout_are_reported(signed, monkeypatch):
    args = signed()
    with pytest.raises(ValueError, match="Unable to start ssh-keygen"):
        approved_accounting(*args, ssh_keygen=str(args[-1] / "missing-ssh-keygen"))

    def timed_out(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", timed_out)
    with pytest.raises(ValueError, match="verification timed out"):
        approved_accounting(*args)


def test_reviewer_ids_are_compared_without_case_or_padding(signed):
    def edit(videos, reviews, members):
        reviews[0]["independent_reviews"][1]["reviewer_id"] = " A "

    with pytest.raises(ValueError, match="Two independent content review records"):
        approved_accounting(*signed(edit))


@pytest.mark.parametrize("reference, message", [
    ({"path": "missing.json", "sha256": "a" * 64}, "Missing source"),
    ({"path": "provenance.json", "sha256": "a" * 64}, "File SHA-256 mismatch"),
    ({"path": "../provenance.json", "sha256": "a" * 64}, "Path traversal"),
])
def test_source_evidence_rejects_missing_changed_or_traversal_paths(signed, reference, message):
    def edit(videos, reviews, members):
        videos[0]["source_provenance"] = reference

    with pytest.raises(ValueError, match=message):
        approved_accounting(*signed(edit))


@pytest.mark.parametrize("problem", ["source_sha256", "duration_ms"])
def test_pts_source_and_duration_must_bind(signed, tmp_path, problem):
    def edit(videos, reviews, members):
        pts_path = tmp_path / videos[0]["decoded_pts_receipt"]["path"]
        receipt = json.loads(pts_path.read_bytes())
        receipt[problem] = "a" * 64 if problem == "source_sha256" else 1
        videos[0]["decoded_pts_receipt"] = save(pts_path, receipt)

    with pytest.raises(ValueError, match="Decoded PTS evidence absent or incomplete"):
        approved_accounting(*signed(edit))


@pytest.mark.parametrize("excluded", [[], [[8_000_000, 8_010_001]]])
def test_intervals_must_cover_exactly_the_clip_duration(signed, excluded):
    def edit(videos, reviews, members):
        videos[1]["excluded_intervals_ms"] = excluded

    with pytest.raises(ValueError, match="Intervals must partition"):
        approved_accounting(*signed(edit))


def test_duplicate_sha_is_rejected_even_for_clips_outside_the_cohort(signed):
    def edit(videos, reviews, members):
        members.append(dict(members[0], video_id="alias"))

    with pytest.raises(ValueError, match="Duplicate clip SHA in split registry"):
        approved_accounting(*signed(edit))


def test_top_level_manifest_and_symlink_must_stay_inside_root(signed, tmp_path):
    args = signed()
    restricted_root = tmp_path / "restricted"
    restricted_root.mkdir()
    with pytest.raises(ValueError, match="outside permitted root"):
        approved_accounting(*args[:-1], restricted_root)
    link = restricted_root / "manifest.json"
    try:
        link.symlink_to(args[0])
    except OSError as exc:
        pytest.skip(f"Symlink fixture unavailable: {exc}")
    with pytest.raises(ValueError, match="outside permitted root"):
        approved_accounting(link, *args[1:-1], restricted_root)
