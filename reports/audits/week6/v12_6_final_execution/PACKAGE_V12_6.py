"""Package V12.6 source and evidence after regression exit receipts exist."""
import csv
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
RAW = OUT / "raw"
V125 = ROOT / "week6_v12_5_execution_evidence.zip"
OUTPUT = ROOT / "week6_v12_6_final_execution_evidence.zip"
OLD_PIN = "7d94421c4f75bbc8236994df71c538d4f507f02207f3e2309f6c1fd3d2ae2355"
BASE = "6712714cc8b5078e17577a858578ac6be965ee32"
CHANGED = (
    "baselines/train_b2.py", "scripts/run_week6_event_validation.py", "scripts/run_week6_independent_test.py",
    "src/bytetrack_adapter.py", "src/scientific_gate_scope.py", "src/week6_native_trace.py",
    "tests/test_dfire_v9_2_review.py", "tests/test_week6_v126_execution.py",
)
NEW_SINCE_V125 = {"scripts/run_week6_independent_test.py","src/week6_native_trace.py","tests/test_week6_v126_execution.py"}
PREVIOUS_LOCAL = {"scripts/run_week6_event_validation.py","src/scientific_gate_scope.py"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


def put(name, data):
    (OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def log_status(name):
    exit_path = RAW/f"{name}.exit"
    if not exit_path.is_file():
        return dict(exit_code=None, summary="NOT_RUN",log=None)
    log = RAW/f"{name}.log"
    code = int(read(exit_path).strip())
    lines = read(log).splitlines()
    summary = next((line.strip(" =") for line in reversed(lines) if re.search(r"\b\d+ (passed|failed|skipped|errors?)\b",line)), None)
    return dict(exit_code=code,summary=summary or f"exit {code}",log=log.relative_to(OUT).as_posix(),
                log_sha256=digest(log.read_bytes()))


def new_source_from_prior(diff, path):
    selected = diff.split(f"diff --git a/{path} b/{path}\n",1)[1].split("\ndiff --git ",1)[0]
    patch = selected.splitlines(keepends=True)
    start = next(index for index,line in enumerate(patch) if line.startswith("@@"))
    return [line[1:] for line in patch[start+1:] if line.startswith("+")]


def pack():
    assert git("rev-parse","HEAD").decode().strip()==BASE
    assert git("branch","--show-current").decode().strip()=="week6/technical-closure-20261208"
    assert not git("diff","--cached","--name-only")
    assert digest(V125.read_bytes())==OLD_PIN
    assert subprocess.run(["git","diff","--check"],cwd=ROOT,capture_output=True).returncode==0
    commands = json.loads(read(RAW/"SNAPSHOT_REGRESSION.command.json"))
    for rec in commands["hashes"]:
        assert digest(Path(rec["Path"]).read_bytes()).upper()==rec["Hash"],rec["Path"]
    with zipfile.ZipFile(V125) as old:
        assert old.testzip() is None
        prior_diff = old.read("SOURCE.diff").decode("utf-8")
        prior_publish = json.loads(old.read("PUBLICATION_MANIFEST.json"))
        for name in ("HUMAN_ACTIONS_REMAINING_ONLY.md","HUMAN_RECEIPT_PREVIEW.json","CANONICAL_AVI_DOSSIER.json"):
            (OUT/name).write_bytes(old.read(name))
    delta = ""
    for name in CHANGED:
        after=(ROOT/name).read_text(encoding="utf-8").splitlines(keepends=True)
        if name in NEW_SINCE_V125:
            before = []
        elif name in PREVIOUS_LOCAL:
            before = new_source_from_prior(prior_diff,name)
        else:
            before = git("show",f"{BASE}:{name}").decode("utf-8").splitlines(keepends=True)
        diff = list(difflib.unified_diff(before,after,fromfile=f"a/{name}" if before else "/dev/null",tofile=f"b/{name}"))
        if diff:
            delta += f"diff --git a/{name} b/{name}\n"
            if not before:
                delta += "new file mode 100644\n"
            delta += "".join(diff)
    (OUT/"SOURCE.diff").write_text(delta,encoding="utf-8")
    test_names = ("TARGETED","TARGETED_FINAL","TARGETED_SNAPSHOT","FULL","FULL_SNAPSHOT",
                  "BROWSER","BROWSER_FOCUSED","BROWSER_FINAL")
    tests = {name:log_status(name) for name in test_names}
    gate = json.loads(read(OUT/"SCIENTIFIC_GATE_RESULT.json"))
    assert gate["phase_3_eligible"] is False
    summary = json.loads(read(OUT/"NEGATIVE_EXPOSURE_SHORTFALL.json"))
    assert summary["outside_technical_passes"]==48 and summary["accepted_seconds"]==0
    pack_status = "PASS" if tests["TARGETED_SNAPSHOT"]["exit_code"]==0 else "NOT_VERIFIED"
    put("TRACE_CAPTURE_TEST_RESULTS.json",dict(status=pack_status,
        scope="synthetic files, real FFmpeg, real ByteTrack, fixture detector outputs and a separate real synthetic YOLO checkpoint",
        checks=["native timebase and exact frame/sample ordinals","paired detections from one inference",
                "per-video tracker reset and full-coverage scoring","EOF classes and source pin",
                "real pinned detector load and capture to scorer","missing production authorization blocks capture"],
        test_nodes=["test_native_capture_real_decode_bytetrack_and_scoring","test_pinned_checkpoint_capture_real_detector",
                    "test_official_capture_stops_before_loading_checkpoint"],
        run=tests["TARGETED_SNAPSHOT"], official="NOT_RUN"))
    put("INDEPENDENT_TEST_RUNNER_RESULTS.json",dict(status=pack_status,
        test_node="test_independent_test_signed_fixture_and_wrong_scope",
        scope="synthetic signed Test scope, fixture Validation Gate, real Test permit verification",
        checks=["exact Validation OP lock","split and physical source overlap","wrong Test permit scope before Test media opens",
                "FAR null at zero exposure","p95 delay and raw artifact plot"],run=tests["TARGETED_SNAPSHOT"],official="NOT_RUN"))
    states = [
        ("Native detector capture",pack_status,"Real FFmpeg/ByteTrack and synthetic YOLO checkpoint; official NOT_RUN"),
        ("Independent Test",pack_status,"Signed synthetic Test scope; independent permit and prelocked Validation OP"),
        ("48 outside-cohort negatives","PARTIAL","15 excluded by exact Train/Test identity; 33 pending owner provenance, 0 released"),
        ("Five HOLD sources","PARTIAL","Four technical dossiers ready; VN_NEG_48 requires clean source; no HOLD removed"),
        ("M0","BLOCKED","22 submissions preserved; Test audit-only; production PTS pins and signed approvals pending"),
        ("Strategy C lineage","PARTIAL","Historical run receipt, checkpoint, config and replay linked; source commit and permit unverified"),
        ("B2","PARTIAL","Train/Val fixture and permit guard; no qualifying checkpoint or production training"),
        ("D-Fire","PARTIAL","752 rows in 257 groups; scope and source rights pending"),
        ("Studio","PARTIAL","Existing listener opened; no data changes from this task; signer handoff ready"),
        ("Scientific Gate","BLOCKED","New scope or valid production permit unavailable; exposure accepted 0"),
        ("Official experiments","NOT_RUN","Scientific Gate and production permits unavailable")]
    for name,test in tests.items():
        state = "PASS" if test["exit_code"]==0 else "FAIL" if test["exit_code"] is not None else "NOT_RUN"
        if name=="BROWSER_FINAL" and state=="PASS" and not re.search(r"\b10 passed\b",test["summary"]):
            state="PARTIAL"
        states.append((name,state,test["summary"]))
    for filename in ("COMPLETED_TASKS.csv","ACCEPTANCE_MATRIX.csv"):
        with (OUT/filename).open("w",encoding="utf-8",newline="") as stream:
            writer=csv.writer(stream)
            writer.writerow(("item","status","evidence"))
            writer.writerows(states)
    groups=summary["groups"]
    report=(
        "# FireWatch Week 6 V12.6\n\n"
        f"Nhánh `week6/technical-closure-20261208`, HEAD `{BASE}`. Source và hồ sơ V12.6 là LOCAL_UNCOMMITTED.\n\n"
        "| Hạng mục | Trạng thái | Bằng chứng |\n| --- | --- | --- |\n"
        +"\n".join(f"| {item} | {state} | {evidence} |" for item,state,evidence in states)
        +"\n\n"
        f"48 nguồn ngoài cohort có {summary['outside_technical_seconds']:.6f} giây đã đạt kỹ thuật từ V12.5. "
        f"{groups['EXCLUDED_EXACT_TRAIN_TEST_BINDING']['video_count']} nguồn khớp SHA đã dùng ở Train/Test "
        f"({groups['EXCLUDED_EXACT_TRAIN_TEST_BINDING']['technical_seconds']:.6f} giây). "
        f"{groups['HOLD_OWNER_BINDING_AND_RIGHTS']['video_count']} nguồn còn chờ bằng chứng nguồn vật lý, split và quyền "
        f"({groups['HOLD_OWNER_BINDING_AND_RIGHTS']['technical_seconds']:.6f} giây). "
        "Gate tính 0/18.000 giây. Bảng eligibility có lý do theo từng video. "
        "Đối chiếu exact SHA, catalog alias và manifest không loại trừ bản quay lại hoặc bản đã transcode.\n\n"
        "Profile NVDEC giới hạn 300 frame ở ba vị trí của VN_NEG_47 chỉ dùng để phân tích thông lượng. "
        "Receipt software full decode V12.5 vẫn là bằng chứng EOF toàn video. VN_NEG_48 chờ nguồn sạch.\n\n"
        "Lỗi Edge đã quan sát thấy span bọc radio bị lớp giao diện chặn click. Harness chuyển sang label của đúng "
        "radio trong sidebar, xác nhận trạng thái đã chọn và đợi Streamlit kết thúc rerun. "
        "Các assertion nghiệp vụ về preview, xác nhận lô, draft và cách ly reviewer giữ nguyên. "
        "Log các lượt lỗi vẫn được lưu.\n\n"
        "Dùng RUNBOOK.md để vận hành capture, OP lock và Test độc lập sau khi có scope và permit thật. "
        "Dùng HUMAN_ACTIONS_REMAINING_ONLY.md để bắt đầu từ POS_08 amendment và phân công đúng role.\n"
    )
    (OUT/"WEEK6_V12_6_FINAL_EXECUTION_REPORT.md").write_text(report,encoding="utf-8")
    files={p.relative_to(OUT).as_posix():p.read_bytes() for p in OUT.rglob("*")
           if p.is_file() and p.name not in {"PUBLICATION_MANIFEST.json","SHA256SUMS.txt"}
           and "__pycache__" not in p.parts}
    candidate=dict(branch="week6/technical-closure-20261208",baseline=BASE,status="LOCAL_UNCOMMITTED",
        v125_evidence_sha256=OLD_PIN,proposed_source=[dict(path=p,sha256=digest((ROOT/p).read_bytes())) for p in CHANGED],
        inherited_local_source=prior_publish.get("candidate_source",[]),
        evidence_paths=sorted([*files,"PUBLICATION_MANIFEST.json","SHA256SUMS.txt"]),
        evidence_root=OUT.relative_to(ROOT).as_posix(),
        publication_note="Approval required. Cumulative dependencies are listed separately; do not stage unrelated changes.")
    files["PUBLICATION_MANIFEST.json"]=(json.dumps(candidate,indent=2)+"\n").encode()
    files["SHA256SUMS.txt"]="".join(f"{digest(data)}  {name}\n" for name,data in sorted(files.items())).encode()
    for name,data in files.items():
        assert Path(name).suffix.lower() not in {".sqlite",".sqlite3",".db",".pem",".mp4",".avi",".pt",".zip"}
        encoding="utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8"
        assert not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{30,}",
            data.decode(encoding,errors="replace")),name
    with zipfile.ZipFile(OUTPUT,"x",zipfile.ZIP_DEFLATED) as zip_file:
        for name,data in sorted(files.items()):
            zip_file.writestr(name,data)
    with zipfile.ZipFile(OUTPUT) as zip_file:
        assert zip_file.testzip() is None and set(zip_file.namelist())==set(files)
        assert all(zip_file.read(name)==data for name,data in files.items())
    for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt"):
        (OUT/name).write_bytes(files[name])
    assert digest(V125.read_bytes())==OLD_PIN
    print(json.dumps(dict(zip=str(OUTPUT),sha256=digest(OUTPUT.read_bytes()),entries=len(files),bytes=OUTPUT.stat().st_size,
                          crc="PASS",tests=tests),indent=2))


if __name__=="__main__":
    pack()
