"""Build a reviewable V12.4 package without redistributing raw research data."""
import csv
import difflib
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
RAW = OUT / "raw"
WEEK = OUT.parent
BASE = "6712714cc8b5078e17577a858578ac6be965ee32"
ZIP = ROOT / "week6_v12_4_recovery_closure_evidence.zip"
PRIOR_ZIP = ROOT / "week6_v12_3_final_gate_evidence.zip"
NEW_SOURCE = ROOT / "src/scientific_gate_scope.py"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


def document(path):
    return json.loads(read(path))


def result(name):
    lines = read(RAW / (name + ".log")).splitlines()
    summary = next((x.strip(" =") for x in reversed(lines) if re.search(r"\d+ (passed|failed|skipped|errors?)", x)),
                   "See raw log")
    return int(read(RAW / (name + ".exit")).strip()), summary


def write(name, text):
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")


def pack():
    prior_hash = sha(PRIOR_ZIP.read_bytes())
    with zipfile.ZipFile(PRIOR_ZIP) as prior:
        assert prior.testzip() is None
    head = git("rev-parse", "HEAD").decode().strip()
    assert head == BASE
    commands = document(RAW / "COMMANDS.json")
    assert commands["head"] == BASE
    for item in commands["source"]:
        assert sha(Path(item["Path"]).read_bytes()).upper() == item["Hash"]
    assert subprocess.run(["git", "diff", "--check"], cwd=ROOT, capture_output=True).returncode == 0
    recovery = document(OUT / "RECOVERY_READBACK.json")
    evidence = document(OUT / "EVIDENCE_SEARCH_INDEX.json")
    backups = document(OUT / "BACKUP_PRESERVATION.json")
    gate = document(OUT / "SCIENTIFIC_GATE_RESULT.json")
    assert gate["phase_3_eligible"] is False
    gate_exit = int(read(RAW / "GATE.exit").strip())
    target, full = result("TARGETED"), result("FULL")
    blast = document(OUT / "COHORT_SOURCE_SCREEN.json")["outside_cohort"]
    rows = [
        ("Review preservation","VERIFIED",f"{recovery['locked_focus_heads']} focus heads locked; "
         f"{backups['locked_submissions_in_backup']} historical locked submissions matched backup"),
        ("POS_08 amendment","PENDING",f"{len(recovery['live']['amendments'])} receipts in current database; 5 existing drafts unchanged"),
        ("Exposure","BLOCKED",f"{recovery['outside_cohort_present']} pinned sources still present outside cohort; "
         f"{blast.get('HOLD_TRAIN_OR_TEST_REFERENCE',0)} flagged for split provenance; 0 / 18000 s accepted"),
        ("Trust and permit evidence","BLOCKED",f"{len(evidence['candidates_with_production_form'])} candidate envelopes/roots in searched production-form JSON"),
        ("Image ablation runner","IMPLEMENTED","Re-verifies Gate and permit from operator config; exact Validation input files and manifest checked"),
        ("PTS and reviewer tools","IMPLEMENTED","Unsigned preparation and pinned signed approval verification; no PTS HOLD released"),
        ("M0 FP/FN","BLOCKED",f"{recovery['m0']['submissions']} locked M0 submissions; 0/50 accepted"),
        ("Targeted","PASS" if target[0]==0 else "FAIL",f"{target[1]}, exit {target[0]}"),
        ("Full","PASS" if full[0]==0 else "FAIL",f"{full[1]}, exit {full[0]}"),
        ("Scientific Gate","BLOCKED",f"phase_3_eligible=false, exit {gate_exit}; authoritative production scope missing"),
        ("Official experiments","NOT_RUN","OP, event ablation, official Test, FAR and Delay remain blocked"),
    ]
    with (OUT/"ACCEPTANCE_MATRIX.csv").open("w",encoding="utf-8",newline="") as stream:
        csv.writer(stream).writerows([("criterion","status","evidence"),*rows])
    write("WEEK6_V12_4_RECOVERY_REPORT.md", """# FireWatch V12.4 — phục hồi bằng chứng và review

Baseline `""" + head + """` trên `week6/technical-closure-20261208`. Bản sửa và bằng chứng còn LOCAL_UNCOMMITTED. Giữ nguyên ZIP V12.3.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
""" + "\n".join(f"| {a} | {b} | {c} |" for a,b,c in rows) + """

DB hiện hành khớp snapshot V12.3. Bốn draft dương có xác nhận xem toàn bộ nhưng 0 interval; negative draft B VN_NEG_46 rev 0 còn thiếu xác nhận. Scan 51 backup và 2 snapshot ngoài kho không phát hiện bản khóa bị mất hoặc thay đổi. Không khôi phục bằng ghi DB.

Ledger có 60 nguồn lịch sử và thêm VN_NEG_48 chỉ có trong cohort chính thức. Kiểm tra bản byte khác SHA cho thấy 110 bản sao fixture pytest; không chấp nhận làm nguồn sạch. Cả 48 nguồn ngoài cohort phải kiểm split provenance, quyền nguồn, nguồn tự quay và độc lập vật lý trước khi trình bổ sung. Giữ 0 giây đã được nghiệm thu. Không đề nghị quay lại trước bước sàng lọc bằng chứng đã có.

Runner chỉ triển khai phần ablation ảnh Validation. Các input đã ký phải được vận hành trên snapshot ổn định. Không sử dụng test key trong production, không ký chứng từ thay người khác và không tự mở Gate. Bằng chứng Rounding95, Geometry149, Test27 PA1, D-Fire Clean V1, benchmark và browser đã có được kế thừa. Hồ sơ 752 dòng/257 nhóm và lineage checkpoint giữ trạng thái chờ bằng chứng thật. Xem `HUMAN_ACTIONS_REMAINING_ONLY.md` và `OPERATOR_AND_SIGNING_WORKFLOW.md`.
""")
    diff = git("diff","--binary","--","scripts/run_week6_ablation.py","scripts/week6/provision_trust_root.py",
               "scripts/validate_week6_gate.py","src/trust_verifier.py","tests/test_week6_trust_verifier.py",
               "tests/test_week6_ablation_execution_guard.py")
    addition = "".join(difflib.unified_diff([], NEW_SOURCE.read_text(encoding="utf-8").splitlines(keepends=True),
                                            fromfile="/dev/null",tofile="b/src/scientific_gate_scope.py"))
    (OUT/"SOURCE.diff").write_bytes(diff+("diff --git a/src/scientific_gate_scope.py b/src/scientific_gate_scope.py\nnew file mode 100644\n"+addition).encode())
    files={p.relative_to(OUT).as_posix():p.read_bytes() for p in OUT.rglob("*")
           if p.is_file() and p.name not in {"SHA256SUMS.txt","PUBLICATION_MANIFEST.json"}}
    linked = {
        "v12_3_final_gate/DFIRE_SOURCE_DECISIONS.csv", "v12_3_final_gate/RECOVERY_SUMMARY.json",
        "v12_3_final_gate/raw/final_attempt/FULL.exit", "v12_3_final_gate/raw/final_attempt/TARGETED.exit",
        "v12_2_codex_followup/raw/BROWSER.log", "v12_2_codex_followup/raw/BROWSER.exit",
        "v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv",
        "v12_2_scientific_closure/CHECKPOINT_LINEAGE_RECOVERY_V12_2.json",
        "v10_1_final_independent_tasks_20261219/AVI_CANONICAL_APPROVAL_PACKAGE.md",
    }
    for name in sorted(linked):
        files["prior/" + name]=(WEEK/name).read_bytes()
    paths = ["scripts/run_week6_ablation.py","scripts/week6/provision_trust_root.py","scripts/validate_week6_gate.py",
             "src/trust_verifier.py","src/scientific_gate_scope.py","tests/test_week6_trust_verifier.py",
             "tests/test_week6_ablation_execution_guard.py"]
    paths.extend((OUT.relative_to(ROOT)/name).as_posix() for name in sorted(files) if not name.startswith("prior/"))
    paths.extend((OUT.relative_to(ROOT)/name).as_posix() for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt"))
    files["PUBLICATION_MANIFEST.json"]=(json.dumps({"head":head,"status":"LOCAL_UNCOMMITTED",
        "v12_3_zip_sha256":prior_hash,"explicit_candidate_paths":paths},indent=2)+"\n").encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(data)}  {name}\n" for name,data in sorted(files.items())).encode()
    for name, data in files.items():
        assert Path(name).suffix.lower() not in {".sqlite",".sqlite3",".db",".zip",".pem",".mp4",".avi",".pt",".engine"}
        enc="utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
        assert not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{30,}",
                             data.decode(enc,errors="replace")), name
    with zipfile.ZipFile(ZIP,"x",zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(files.items()):
            archive.writestr(name,data)
    with zipfile.ZipFile(ZIP) as archive:
        assert archive.testzip() is None and set(archive.namelist())==set(files)
        assert all(sha(archive.read(name))==sha(data) for name,data in files.items())
    for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt"):
        (OUT/name).write_bytes(files[name])
    assert sha(PRIOR_ZIP.read_bytes())==prior_hash
    print(json.dumps({"zip":str(ZIP),"sha256":sha(ZIP.read_bytes()),"bytes":ZIP.stat().st_size,
                      "entries":len(files),"crc":"PASS","preserved_v12_3_sha256":prior_hash},indent=2))


if __name__ == "__main__":
    pack()

