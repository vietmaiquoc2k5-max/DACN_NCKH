"""Package the follow-up and retain the original V12.2 handoff ZIP unchanged."""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
RAW = OUT / "raw"
ZIP = ROOT / "week6_v12_2_scientific_closure_evidence.zip"
BACKUP = ROOT / "week6_v12_2_scientific_closure_handoff_6712714c.zip"
ORIGINAL_SHA = "a9a761668a999e9a107be5f7713de254c0875716da30181b26a2c69b318cdf5c"
BASELINE = "6712714cc8b5078e17577a858578ac6be965ee32"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


def write(name, data):
    (OUT / name).write_text(data, encoding="utf-8", newline="\n")


def emit_csv(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def state(name):
    code = int(read(RAW / (name + ".exit")).strip())
    log = read(RAW / (name + ".log"))
    summary = next((line.strip(" =") for line in reversed(log.splitlines())
                    if re.search(r"\d+ (passed|failed|skipped|errors?)\b", line)), "See raw log")
    return code, summary


def report():
    commands = json.loads(read(RAW / "COMMANDS.json"))
    assert git("rev-parse", "HEAD").decode().strip() == commands["head"] == BASELINE
    for item in commands["source"]:
        assert sha(Path(item["Path"]).read_bytes()).upper() == item["Hash"]
    diff = git("diff","--no-ext-diff","--","src/trust_verifier.py","tests/test_week6_trust_verifier.py")
    (OUT / "SOURCE.diff").write_bytes(diff)
    targeted, full, browser = state("TARGETED"), state("FULL"), state("BROWSER")
    gate = json.loads(read(RAW / "gate/trust_verifier_gate_result.json"))
    assert gate["phase_3_eligible"] is False
    row_data = [
        ("Browser Edge", "PASS" if browser[0] == 0 else "FAIL", "NEW_EXECUTION", f"{browser[1]}, exit {browser[0]}"),
        ("Trust verifier and candidate", "PASS" if targeted[0] == 0 else "FAIL", "NEW_EXECUTION", f"{targeted[1]}, exit {targeted[0]}"),
        ("Full regression", "PASS" if full[0] == 0 else "FAIL", "NEW_EXECUTION", f"{full[1]}, exit {full[0]}"),
        ("D-Fire", "VERIFIED", "HISTORICAL_PLUS_MANIFEST_READBACK", "12983 images, 19589 bboxes. Internal materialization and preflight only"),
        ("Exports / FPS", "PASS", "HISTORICAL", "OpenVINO CPU 7.704; TensorRT FP32 21.873; TensorRT FP16 42.394 FPS/stream, all 3/3"),
        ("Scientific Gate", "BLOCKED", "NEW_EXECUTION", "0/5 positive, 0 s exposure, phase_3_eligible=false"),
        ("Error catalog", "BLOCKED", "HISTORICAL", "0/50 accepted; 22 submissions and 38 PTS HOLD"),
        ("Official experiment", "NOT_RUN", "N/A", "No official Operating Point, ablation, FAR or delay results"),
    ]
    emit_csv("ACCEPTANCE_MATRIX.csv", ["criterion","status","provenance","evidence"], row_data)
    write("WEEK6_V12_2_FINAL_CLOSURE_REPORT.md", f"""# FireWatch Tuần 6 — V12.2 Codex

HEAD local và GitHub được đối chiếu tại `{BASELINE}` trên `week6/technical-closure-20261208`. Bản sửa hiện **LOCAL_UNCOMMITTED**. Xem `SOURCE.diff` và fingerprint trong `raw/COMMANDS.json`.

| Hạng mục | Kết quả | Bằng chứng |
| --- | --- | --- |
{chr(10).join(f'| {name} | {status} | {evidence} |' for name,status,_,evidence in row_data)}

## Đã sửa

`src/trust_verifier.py` giữ riêng kết quả kiểm receipt và nghiệm thu khoa học. Gate chỉ báo đếm chẩn đoán khi chưa bind tập sự kiện, timeline/cohort và phạm vi permit từ nguồn đã pin độc lập. Dữ liệu bundle sai kiểu được trả về dưới dạng Gate BLOCKED. `tests/test_week6_trust_verifier.py` kiểm đúng contract này. Giữ nguyên Phase 3 guard và sản phẩm reviewer. Không phát hành trust root hay chữ ký.

Lỗi WinError 5 trong full suite bàn giao thuộc thao tác publish file fixture trên Windows. Ca atomic no-replace đã pass riêng trong log bàn giao. Lượt mới dùng native Windows và fixture riêng. Log lỗi gốc được giữ; xem TARGETED/FULL mới để kết luận.

## Điều kiện khoa học

D-Fire nội bộ có 9.037/1.793/2.153 ảnh theo Train/Validation/Test, manifest SHA-256 `c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`. Các dòng nguồn lịch sử còn trong strict gồm 598 Train, 154 Validation, 991 Test PA1; 653 nhóm near-duplicate vẫn cách ly. Scientific Gate chỉ ghi nhận 0 giây, thiếu 18.000 giây. Trong ledger lịch sử 19.044,44 giây, có 1.197,36 giây thuộc ứng viên Validation có EOF kỹ thuật; chưa phải exposure đã chấp nhận. Với 0 giây, FAR không xác định.

Studio đang chạy tại http://127.0.0.1:8514 và đã được mở. Vai trò và thao tác cụ thể nằm trong `HUMAN_ACTIONS_REQUIRED.md` và `HUMAN_REVIEW_RESUME_COMMANDS.md`. Giữ ranh giới Tuần 6. Commit và push chờ phê duyệt.
""")


def package():
    report()
    existing = ZIP.read_bytes()
    if sha(existing) == ORIGINAL_SHA:
        if not BACKUP.exists():
            with BACKUP.open("xb") as stream:
                stream.write(existing)
    assert sha(BACKUP.read_bytes()) == ORIGINAL_SHA
    include_folders = {"benchmarks", "browser_regression", "checkpoint_lineage", "dataset", "error_analysis",
                       "exposure", "ground_truth", "official_experiments"}
    files = {}
    provenance = {}
    with zipfile.ZipFile(BACKUP) as prior:
        assert prior.testzip() is None
        for name in prior.namelist():
            parts = name.split("/")
            if len(parts) != 3 or parts[1] not in include_folders:
                continue
            if parts[2] == "HUMAN_ACTIONS_REQUIRED_V12_1.md":
                continue
            logical = "handoff/" + "/".join(parts[1:])
            files[logical] = prior.read(name)
            provenance[logical] = "HISTORICAL_HANDOFF_ARTIFACT"
    tracked = [
        "reports/audits/week6/v12_2_scientific_closure/raw/FULL_REGRESSION_V12_2.log",
        "reports/audits/week6/v12_2_scientific_closure/raw/FULL_REGRESSION_V12_2.exit",
        "reports/audits/week6/v12_2_scientific_closure/raw/V7_CANDIDATE_UNSANDBOXED.log",
    ]
    for path in tracked:
        name = "handoff/regression/" + Path(path).name
        files[name] = git("cat-file", "blob", f"{BASELINE}:{path}")
        provenance[name] = "COMMITTED_" + BASELINE
    prior_raw = "reports/audits/week6/v11_2_blocker_closure/raw/"
    for relative in ("CPU_V12_1.log", "CPU_V12_1.exit", "CPU_V12_1.command.json",
                     "cpu_v12_1/cpu_BENCHMARK.json", "FP16_V12_1.log", "FP16_V12_1.exit",
                     "FP16_V12_1.command.json", "fp16_v12_1/fp16_BENCHMARK.json",
                     "DFIRE_LOADER_PREFLIGHT_V12.log", "DFIRE_LOADER_PREFLIGHT_V12.exit",
                     "NEGATIVE_EOF_RESULTS.json"):
        name = "handoff/prior_raw/" + relative
        files[name] = git("cat-file", "blob", f"{BASELINE}:{prior_raw}{relative}")
        provenance[name] = "COMMITTED_" + BASELINE
    for p in sorted(OUT.rglob("*")):
        if not p.is_file() or p.name in {"ARTIFACT_PROVENANCE_INDEX.csv","SHA256SUMS.txt","PUBLICATION_MANIFEST.json"}:
            continue
        name = p.relative_to(OUT).as_posix()
        files[name] = p.read_bytes()
        provenance[name] = "NEW_EXECUTION_OR_LOCAL_UNCOMMITTED"
    for name, data in files.items():
        assert Path(name).suffix.lower() not in {".sqlite", ".db", ".zip", ".mp4", ".avi", ".pt", ".engine", ".pem"}
        decoded = data.decode("utf16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf8", errors="replace")
        assert not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[a-zA-Z0-9]{32,}|github_pat_[a-zA-Z0-9_]{30,}", decoded), name
    emit_csv("ARTIFACT_PROVENANCE_INDEX.csv", ["path","provenance","sha256"],
             [(name, provenance[name], sha(data)) for name,data in sorted(files.items())])
    files["ARTIFACT_PROVENANCE_INDEX.csv"] = (OUT / "ARTIFACT_PROVENANCE_INDEX.csv").read_bytes()
    scope = [
        "src/trust_verifier.py","tests/test_week6_trust_verifier.py",
        *[f"{OUT.relative_to(ROOT).as_posix()}/{p}" for p in files if not p.startswith("handoff/")],
        f"{OUT.relative_to(ROOT).as_posix()}/SHA256SUMS.txt",
        f"{OUT.relative_to(ROOT).as_posix()}/PUBLICATION_MANIFEST.json",
    ]
    manifest = json.dumps({"base_commit":BASELINE,"status":"LOCAL_UNCOMMITTED","candidate_paths":scope,
                           "original_handoff_sha256":ORIGINAL_SHA}, indent=2) + "\n"
    write("PUBLICATION_MANIFEST.json",manifest)
    files["PUBLICATION_MANIFEST.json"] = manifest.encode()
    sums = "".join(f"{sha(data)}  {name}\n" for name,data in sorted(files.items()))
    write("SHA256SUMS.txt",sums)
    files["SHA256SUMS.txt"] = sums.encode()
    with tempfile.TemporaryDirectory(dir=ROOT / ".tools") as d:
        temporary = Path(d) / ZIP.name
        with zipfile.ZipFile(temporary,"x",zipfile.ZIP_DEFLATED) as z:
            for name,data in files.items():
                z.writestr(name,data)
        with zipfile.ZipFile(temporary) as z:
            assert z.testzip() is None and set(z.namelist()) == set(files)
            assert all(sha(z.read(n)) == sha(v) for n,v in files.items())
        assert ZIP.read_bytes() == existing
        os.replace(temporary,ZIP)
    print(json.dumps({"zip":str(ZIP),"sha256":sha(ZIP.read_bytes()),"bytes":ZIP.stat().st_size,
                      "files":len(files),"crc":"PASS","handoff_preserved":str(BACKUP)},indent=2))


if __name__ == "__main__":
    package()

