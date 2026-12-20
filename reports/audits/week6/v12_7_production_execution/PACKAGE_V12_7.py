"""Verify fingerprinted V12.7 results and assemble the local publication candidate."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
RAW = OUT / "raw"
PRIOR = ROOT / "week6_v12_6_final_execution_evidence.zip"
ZIP = ROOT / "week6_v12_7_production_execution_evidence.zip"
BASE = "12904b48cd1c3df16748de9d8e44537004672f4b"
PIN = "09dcade803df797fc41d01e165a43e4c176b9ddf62f5d879fddadc576456d24a"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig")


def doc(path):
    return json.loads(read(path))


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def test_result(name):
    status = int(read(RAW / f"{name}.exit").strip())
    log = read(RAW/f"{name}.log")
    summary = next((line.strip(" =") for line in reversed(log.splitlines())
                    if re.search(r"\b\d+ (passed|failed|skipped|errors?)\b",line)),None)
    return status, summary or f"exit {status}"


def package():
    assert git("rev-parse","HEAD").decode().strip()==BASE
    assert git("branch","--show-current").decode().strip()=="week6/technical-closure-20261208"
    assert not git("diff","--cached","--name-only")
    assert sha(PRIOR.read_bytes())==PIN
    inputs = doc(RAW/"REGRESSION_COMMANDS.json")
    source = {}
    for item in inputs["hashes"]:
        path = Path(item["Path"])
        pin = sha(path.read_bytes())
        assert pin.upper()==item["Hash"]
        source[path.relative_to(ROOT).as_posix()] = pin
    assert set(git("diff","--name-only").decode().splitlines()) == set(source)
    git("diff","--check","--",*source)
    (OUT/"SOURCE.diff").write_bytes(git("diff",BASE,"--",*source))
    status = doc(OUT/"HUMAN_PROGRESS_RECEIPT.json")
    exposure = doc(OUT/"EXPOSURE_STAGE_LEDGER.json")
    gate = doc(OUT/"SCIENTIFIC_GATE_RESULT.json")
    publication = doc(OUT/"PUBLICATION_VERIFICATION.json")
    assert publication["remote_head"]==BASE and gate["phase_3_eligible"] is False
    weights = doc(OUT/"B2_INPUT_PREFLIGHT.json") if (OUT/"B2_INPUT_PREFLIGHT.json").is_file() else {}
    b2_exit,b2_log = test_result("B2_INPUT_VERIFIED")
    targeted,target_log = test_result("TARGETED")
    full,full_log = test_result("FULL")
    b2_disposition = (
        "9.037 Train + 1.793 Validation images and labels checked; initial MobileNetV3-Small weights "
        "verified and synthetic forward ran; official training NOT_RUN"
        if b2_exit==0 and weights.get("status")=="B2_INPUT_PREFLIGHT_PASS" else
        "B2 actual input preflight failed; see retained log"
    )
    state = [
        ("Published V12.2–V12.6","VERIFIED","62 V12.6 ZIP entries match Git bytes; 61 hashes; remote HEAD matches"),
        ("Existing Studio","PARTIAL","HTTP 200; production process source/pins unverified; no restart"),
        ("POS_08 amendment","PENDING_HUMAN" if not status.get("pos08_amendments") else "RECEIPT_FOUND",
         "Inspect HUMAN_PROGRESS_RECEIPT.json before requesting any duplicate submission"),
        ("Negative exposure","BLOCKED","15 exclusions retained; 33 owner work items; 0 s newly eligible or admitted"),
        ("Technical HOLD","PENDING_HUMAN","4 source dossiers prepared; VN_NEG_48 requires the clean master"),
        ("PTS import","PENDING_HUMAN","Unsigned, pinned checklist for 38 cases prepared; production roles and receipt needed"),
        ("Error Catalog","BLOCKED","22 M0 cases submitted; no new verified FP/FN or authorized mining"),
        ("D-Fire","PENDING_HUMAN","257-group authority dossier preserved; no new rights approvals"),
        ("B2 input preflight","PASS" if b2_exit==0 else "FAIL",b2_disposition),
        ("Official experiment","NOT_RUN","Missing independently pinned authority scope and applicable production permits"),
        ("Scientific Gate","BLOCKED","phase_3_eligible=false; 0 of 18,000 seconds eligible"),
        ("Targeted","PASS" if targeted==0 else "FAIL",target_log+f", exit {targeted}"),
        ("Full","PASS" if full==0 else "FAIL",full_log+f", exit {full}"),
        ("Browser","INHERITED","V12.6 10/10; no Studio/browser code changed"),
    ]
    with (OUT/"ACCEPTANCE_MATRIX.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(("item","status","evidence"))
        writer.writerows(state)
    studio = status["studio_store"]
    report = (
        "# FireWatch Week 6 V12.7\n\n"
        f"Source đã publication và remote tại lần kiểm tra đều là `{BASE}`. Sửa B2 V12.7 và hồ sơ này chưa commit.\n\n"
        "| Hạng mục | Trạng thái | Bằng chứng |\n| --- | --- | --- |\n"
        + "\n".join(f"| {a} | {b} | {c} |" for a,b,c in state)
        + "\n\n"
        f"48 nguồn ngoài cohort có {exposure['technical_outside_48_sec']:.6f} giây đạt kỹ thuật từ V12.6. "
        f"15 nguồn đã khớp Train/Test ({exposure['outside_excluded_exact_train_test_sec']:.6f} giây) được giữ ngoài đề xuất. "
        f"33 nguồn còn lại ({exposure['outside_pending_owner_sec']:.6f} giây) có hàng đợi xác minh quyền, nhóm nguồn vật lý và split. "
        "Các SHA không tự chứng minh độc lập vật lý.\n\n"
        f"Trong cohort hiện hành, {exposure['existing_non_hold_technical_sec']:.2f} giây đạt kỹ thuật trước khi xét bốn hồ sơ HOLD. "
        f"Bốn nguồn HOLD thêm {exposure['held_technical_receipts_sec']:.6f} giây bằng chứng decode độc lập về bước kỹ thuật. "
        "Số này không phải thời lượng âm tính mới. VN_NEG_48 vẫn cần master sạch. "
        f"Scientific Gate chấp nhận {exposure['gate_accepted_sec']:,.0f}/18.000 giây. "
        "Phần cần thu mới chỉ tính sau khi các nguồn có thể khôi phục được quyết định, nên shortfall Gate hiện tại là 5 giờ.\n\n"
        f"Đọc ổn định kho Studio ghi nhận {studio.get('submitted_count','chưa xác minh')} submission "
        f"và {studio.get('submitted_with_matching_audit','chưa xác minh')} submission khớp audit revision/payload. "
        "Fingerprint toàn kho Studio đã thay đổi kể từ V12.6. Đối chiếu riêng các review head đã ghi trong hồ sơ ở "
        "`HUMAN_PROGRESS_RECEIPT.json`. Kho M0 không thay đổi theo lần đọc cuối.\n\n"
        "B2 preflight lần đầu vấp khác bố cục đường dẫn đã materialize. Trainer hỗ trợ cả hai bố cục; "
        "xác minh ảnh/nhãn Train/Val và membership vẫn bắt buộc, bộ Test không được mở. "
        "Raw log của các lượt lỗi được giữ lại. V12.6 ZIP bảo toàn checksum.\n"
    )
    (OUT/"WEEK6_V12_7_PRODUCTION_EXECUTION_REPORT.md").write_text(report,encoding="utf-8")
    files = {path.relative_to(OUT).as_posix():path.read_bytes() for path in OUT.rglob("*")
             if path.is_file() and path.name not in {"PUBLICATION_MANIFEST.json","SHA256SUMS.txt"}
             and "__pycache__" not in path.parts}
    manifest = dict(branch="week6/technical-closure-20261208",published_head=BASE,remote_head=BASE,
        status="LOCAL_UNCOMMITTED",v126_zip_sha256=PIN,source_fingerprints=source,
        evidence_paths=sorted([*files,"PUBLICATION_MANIFEST.json","SHA256SUMS.txt"]),
        official_training="NOT_RUN",official_phase3="NOT_RUN")
    files["PUBLICATION_MANIFEST.json"] = (json.dumps(manifest,indent=2)+"\n").encode()
    files["SHA256SUMS.txt"] = "".join(f"{sha(data)}  {name}\n" for name,data in sorted(files.items())).encode()
    for name,data in files.items():
        assert Path(name).suffix.lower() not in {".sqlite3",".sqlite",".db",".pem",".pth",".pt",".mp4",".avi",".zip"},name
        encoding = "utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8"
        assert not re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{32,}|github_pat_[A-Za-z0-9_]{30,}",
                             data.decode(encoding,errors="replace")),name
    with zipfile.ZipFile(ZIP,"x",zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(files.items()):
            archive.writestr(name,data)
    with zipfile.ZipFile(ZIP) as archive:
        assert archive.testzip() is None and set(archive.namelist())==set(files)
        assert all(archive.read(name)==data for name,data in files.items())
    for name in ("PUBLICATION_MANIFEST.json","SHA256SUMS.txt"):
        (OUT/name).write_bytes(files[name])
    assert sha(PRIOR.read_bytes())==PIN
    print(json.dumps(dict(zip=str(ZIP),sha256=sha(ZIP.read_bytes()),entries=len(files),crc="PASS",
        targeted=target_log,full=full_log,b2_preflight=b2_log,phase_3_eligible=gate["phase_3_eligible"]),indent=2))


if __name__=="__main__":
    package()
