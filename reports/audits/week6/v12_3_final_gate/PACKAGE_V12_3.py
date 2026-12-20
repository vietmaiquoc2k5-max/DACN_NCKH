"""Package V12.3 dirty source, final test logs and Week 6 evidence."""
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
FINAL = RAW / "final_attempt"
BASELINE = "6712714cc8b5078e17577a858578ac6be965ee32"
TARGET = ROOT / "week6_v12_3_final_gate_evidence.zip"
V122 = ROOT / "week6_v12_2_scientific_closure_evidence.zip"
WEEK = OUT.parent
NEW = "src/scientific_gate_scope.py"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def state(name):
    code = int(read(FINAL / f"{name}.exit").strip())
    log = read(FINAL / f"{name}.log")
    result = next((x.strip(" =") for x in reversed(log.splitlines())
                   if re.search(r"\b\d+ (passed|failed|skipped|errors?)\b", x)), "See raw log")
    return code, result


def run():
    assert git("rev-parse","HEAD").decode().strip() == BASELINE
    commands = json.loads(read(FINAL / "COMMANDS.json"))
    assert commands["head"] == BASELINE
    for item in commands["source"]:
        assert digest(Path(item["Path"]).read_bytes()).upper() == item["Hash"]
    check = subprocess.run(["git","diff","--check"], cwd=ROOT, capture_output=True)
    assert check.returncode == 0
    codes = {name: state(name) for name in ("TARGETED", "FULL")}
    v122_before = digest(V122.read_bytes())
    prior = WEEK / "v12_2_codex_followup"
    gate = json.loads(read(RAW / "production_final/trust_verifier_gate_result.json"))
    assert gate["phase_3_eligible"] is False
    assert gate["admissible_negative_exposure_sec"] == 0
    recovery = json.loads(read(OUT / "RECOVERY_SUMMARY.json"))
    assert recovery["accepted_seconds"] == gate["admissible_negative_exposure_sec"]
    rows = [
        ("Scope-bound Gate","TESTED" if codes["TARGETED"][0]==0 else "FAIL",
         "Owner-signed pin, exact evidence, native timeline and scoped permit checked; fixture PASS only"),
        ("Production Gate","BLOCKED","Missing approved operator configuration and signed human inputs, 0/5 positive"),
        ("Exposure","BLOCKED","0/18000 s accepted; 1197.36 s technical candidates; 48 outside cohort"),
        ("Dataset","PARTIAL","12983 images and 19589 boxes existing; 752 Train/Val rows in 257 source groups pending"),
        ("M0 / Strategy C / B2","PARTIAL","Existing lineage receipts; authorized run/dataset linkage and B2 still missing"),
        ("FP/FN catalog","BLOCKED","0/50 accepted; 22 submitted; 38 PTS HOLD; 19 Test audit-only"),
        ("Browser","PASS (V12.2 reference)","3 passed, exit 0; no Studio UI/test source change"),
        ("Targeted","PASS" if codes["TARGETED"][0]==0 else "FAIL",f"{codes['TARGETED'][1]}, exit {codes['TARGETED'][0]}"),
        ("Full","PASS" if codes["FULL"][0]==0 else "FAIL",f"{codes['FULL'][1]}, exit {codes['FULL'][0]}"),
        ("Phase 3 / OP / ablation / metrics","NOT_RUN","No official execution or FAR/Delay plot at 0 accepted seconds"),
    ]
    with (OUT/"ACCEPTANCE_MATRIX.csv").open("w",encoding="utf-8",newline="") as f:
        csv.writer(f).writerows([("item","status","evidence"), *rows])
    text = """# FireWatch V12.3 — Gate và hồ sơ người duyệt

Nhánh `week6/technical-closure-20261208`, baseline `6712714cc8b5078e17577a858578ac6be965ee32`. Source và bằng chứng V12.3 còn LOCAL_UNCOMMITTED. Diff gồm thay đổi V12.2 chưa commit và phần V12.3 bổ sung.

Gate dùng pin trust root và scope riêng do nhà vận hành xác nhận, chữ ký chủ dự án, receipt đúng source/timeline và permit gắn artifact. Tính exposure bằng hợp khoảng tick nửa mở và timebase hữu tỷ, kiểm trùng nguồn vật lý theo cohort đã phê duyệt. Đường bundle legacy vẫn chỉ chẩn đoán. Runner chính thức chưa nhận một file Gate JSON như quyền chạy.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
""" + "\n".join(f"| {a} | {b} | {c} |" for a,b,c in rows) + """

Exposure ledger 60 nguồn lịch sử, 19044.435984 giây. Cohort 13 nguồn có 2 cần xác nhận độc lập, 1 draft B, 5 cần phân xử sau khi xác nhận độc lập, 5 technical hold. Nếu toàn bộ 1197.36 giây kỹ thuật qua nghiệm thu, phần thiếu giả định còn 16802.64 giây; hiện thiếu 18000 giây. Xem ledger từng nguồn để ưu tiên phục hồi trước thu bổ sung.

Studio hiện có đã mở tại http://127.0.0.1:8514. Bắt đầu POS_08 theo `STUDIO_WORKFLOW.md`. Không có receipt mới do Codex tự ký. Snapshot D-Fire và benchmark CPU/GPU đã đạt được giữ nguyên. Phê duyệt publication riêng.
"""
    (OUT/"WEEK6_V12_3_REPORT.md").write_text(text,encoding="utf-8")
    diff = git("diff","--no-ext-diff","--","scripts/validate_week6_gate.py","src/trust_verifier.py","tests/test_week6_trust_verifier.py")
    new_diff = "".join(difflib.unified_diff([], (ROOT/NEW).read_text(encoding="utf-8").splitlines(keepends=True),
                                              fromfile="/dev/null", tofile="b/"+NEW))
    (OUT/"SOURCE.diff").write_bytes(diff + (f"diff --git a/{NEW} b/{NEW}\nnew file mode 100644\n"+new_diff).encode())
    files = {p.relative_to(OUT).as_posix():p.read_bytes() for p in OUT.rglob("*")
             if p.is_file() and p.name not in {"SHA256SUMS.txt", "PUBLICATION_MANIFEST.json"}}
    references = {
        "v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv",
        "v11_2_blocker_closure/raw/NEGATIVE_EOF_RESULTS.json",
        "v12_2_scientific_closure/CHECKPOINT_LINEAGE_RECOVERY_V12_2.json",
        "v12_2_scientific_closure/raw/BROWSER_3_TESTS_REPRO.log",
        "v12_2_scientific_closure/raw/BROWSER_3_TESTS_REPRO.exit",
        "v10_1_final_independent_tasks_20261219/AVI_CANONICAL_APPROVAL_PACKAGE.md",
    }
    for rel in sorted(references):
        path = f"reports/audits/week6/{rel}"
        files["baseline/" + rel] = git("cat-file","blob",f"{BASELINE}:{path}")
    files["prior_v12_2/TARGETED.exit"] = (prior/"raw/TARGETED.exit").read_bytes()
    files["prior_v12_2/FULL.exit"] = (prior/"raw/FULL.exit").read_bytes()
    files["prior_v12_2/BROWSER.log"] = (prior/"raw/BROWSER.log").read_bytes()
    files["prior_v12_2/BROWSER.exit"] = (prior/"raw/BROWSER.exit").read_bytes()
    files["prior_v12_2/REMAINING_BLOCKERS.csv"] = (prior/"REMAINING_BLOCKERS.csv").read_bytes()
    manifest = {"baseline":BASELINE,"status":"LOCAL_UNCOMMITTED","v12_2_zip_sha256":v122_before,
                "proposed_paths":["src/scientific_gate_scope.py","src/trust_verifier.py",
                                  "scripts/validate_week6_gate.py","tests/test_week6_trust_verifier.py",
                    *[f"{OUT.relative_to(ROOT).as_posix()}/{name}" for name in sorted(files)
                      if not name.startswith(("baseline/", "prior_v12_2/"))],
                    *[f"{OUT.relative_to(ROOT).as_posix()}/{name}" for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt")]]}
    files["PUBLICATION_MANIFEST.json"] = (json.dumps(manifest,indent=2)+"\n").encode()
    files["SHA256SUMS.txt"] = "".join(f"{digest(data)}  {name}\n" for name,data in sorted(files.items())).encode()
    for name,data in files.items():
        assert Path(name).suffix.lower() not in {".pem",".sqlite3",".db",".avi",".mp4",".pt",".engine",".zip"}
        enc = "utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8"
        assert not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{30,}|ghp_[A-Za-z0-9]{32,}",
                             data.decode(enc,errors="replace")), name
    with zipfile.ZipFile(TARGET,"x",zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            z.writestr(name,data)
    with zipfile.ZipFile(TARGET) as z:
        assert z.testzip() is None and set(z.namelist()) == set(files)
        assert all(digest(z.read(n)) == digest(data) for n,data in files.items())
    for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt"):
        (OUT/name).write_bytes(files[name])
    assert digest(V122.read_bytes()) == v122_before
    print(json.dumps(dict(zip=str(TARGET),sha256=digest(TARGET.read_bytes()),entries=len(files),
                          bytes=TARGET.stat().st_size,crc="PASS"),indent=2))


if __name__ == "__main__":
    run()

