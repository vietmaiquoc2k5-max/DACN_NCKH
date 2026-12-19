# Đối chiếu artifact V7.1

Mốc so sánh là `f918eb0eeee177fea0433525fc90c9ecefdf1bb9`. Hai bảng V7 được so với blob ở mốc này sau chuẩn hóa CRLF. Cột Artifact ID dùng số dòng của WORKSPACE_INVENTORY.csv, tính tiêu đề là dòng 1. Mọi liên kết external đều khớp đường dẫn hoặc mã ẩn, kích thước, SHA-256, run ID và source SHA được ghi trong inventory, kể cả trường trống. Không công bố nội dung, đường dẫn riêng hay định danh cá nhân.

| Nhóm | Tham chiếu | SHA-256 phân biệt | Tệp khớp byte và kích thước | Có SHA nguồn | Có mã chạy |
|---|---:|---:|---:|---:|---:|
| Khác SHA checkout |181|65|181|181|40|
| External |8743|4387|8743|10|10|

- 181 khai báo nguồn khớp JSON và quy về 19 commit. 173 nguồn là tổ tiên của checkout tương ứng, 173 là tổ tiên của mốc V7. Hai tập khác nhau tại V7-17386 và V7-18279. Dùng cột Source vs integration V7 để lọc 8 dòng NOT_ANCESTOR khi đánh giá tích hợp. Giữ riêng theo revision và kiểm tra diff trước khi tái sử dụng.
- 2 mã chạy khớp V7, 26 mã đọc thêm từ run_id và 12 từ evaluation_run_id. 141 mục thiếu mã. Mười bản sao biên nhận Telegram có mã pre-live-test-baseline và SHA nguồn. Không suy ra đã gửi Telegram thật.
- 8733 external chưa có liên kết nguồn hoặc mã chạy xác minh được. Một tệp riêng có khai báo run_id chưa đối chiếu độc lập (UNBOUND_DECLARATION). UNKNOWN biểu thị chưa có thông tin theo phép đọc này, gồm cả tệp nhị phân hay báo cáo không có khái niệm lần chạy. Không nạp checkpoint để đọc metadata. Cần biên nhận liên kết digest với run ID, revision và dữ liệu trước khi dùng làm bằng chứng thực nghiệm. RECOVERED chỉ là khai báo trong tệp khớp hash, chưa chứng minh lần chạy sạch hay tái lập được. Không chuyển trạng thái khoa học.
- Hai bản sao fix4-clean-30239cc1-autocrlf-false và fix4-clean-30239cc1-autocrlf-true ở 30239cc18f07a963b97461e7191b8d11e2e70cbf. Mỗi bản chỉ có 29045 mục D đã stage, không có diff chưa stage hoặc tệp untracked. Cả hai có SHA-256 stdout status `214ef1384d0c301f39b2f0fc5f061f43fb765c4d0274da40eb4c12b319438f31`, cached diff name-status `28fa0f1f2866313da1fbff00ce55fbc8ad06d02e1c54e40b864ce9300d66be01`. Không sửa index hoặc working tree.

## Lệnh và mã thoát

Từ thư mục gốc worktree tích hợp, Python 3.11, PowerShell. Hai khối Python bên dưới được chuyển lần lượt bằng here-string qua `python -`, cả hai exit 0. Khi chạy lại, dùng bản checkout riêng có thư mục đầu ra trống, không dùng python -O. Khối đầu cần quyền đọc kho cục bộ. Khối thứ hai bổ sung các trường vào đúng bảng vừa tạo. Các lệnh Git kiểm tra fix4-clean đều exit 0. Với merge-base --is-ancestor, exit 1 nghĩa là không có quan hệ tổ tiên theo hướng kiểm tra. Các đường dẫn ẩn chỉ được đối chiếu trong bộ nhớ.

```python
"""Read-only reconciliation of V7 references. Run from the repository root."""

import csv
import hashlib
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

BASE = "f918eb0eeee177fea0433525fc90c9ecefdf1bb9"
ROOT = Path("D:/workspace")
OLD = Path("reports/audits/final_closure")
SOURCE_FIELDS = ("source_sha", "git_sha", "source_commit", "commit_sha", "git_commit")


def git(path: Path, *args: str) -> subprocess.CompletedProcess:
    """Read Git metadata without refreshing the index."""
    return subprocess.run(
        ["git", "--no-optional-locks", "-c", f"safe.directory={path.resolve().as_posix()}",
         "-C", path, *args], capture_output=True
    )


def read_table(name: str) -> list[list[str]]:
    """Require the exact V7 committed table, independent of checkout EOL."""
    path = OLD / name
    raw = git(Path.cwd(), "show", f"{BASE}:{path.as_posix()}")
    raw.check_returncode()
    assert raw.stdout.replace(b"\r\n", b"\n") == path.read_bytes().replace(b"\r\n", b"\n")
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.reader(stream))


def resolve(entries: dict) -> dict:
    """Reverse local aliases only in memory by scanning the corresponding workspace."""
    found = defaultdict(list)
    todo = defaultdict(dict)
    for index, row in entries.items():
        workspace = ROOT / row[0]
        if row[4].startswith("local/"):
            todo[workspace][row[4]] = index
        else:
            found[index].append(workspace / row[4])
    for workspace, wanted in todo.items():
        extensions = {Path(ref).suffix for ref in wanted}
        for directory, dirs, files in os.walk(workspace):
            dirs[:] = [d for d in dirs if not d.startswith((".git", ".venv")) and
                       d not in ("site-packages", "__pycache__", "node_modules", "temp_pytest",
                                 "build", "dist", ".pytest_cache", "studio-chrome")]
            for filename in files:
                suffix = os.path.splitext(filename)[1].lower()
                if suffix not in extensions:
                    continue
                path = Path(directory) / filename
                rel = path.relative_to(workspace).as_posix()
                token = hashlib.sha256(rel.encode()).hexdigest()[:24]
                ref = f"local/{token}{suffix}"
                if ref in wanted:
                    found[wanted[ref]].append(path)
    return found


@cache
def ancestry(source: str, head: str) -> str:
    """Distinguish an unresolved object from an existing non-ancestor."""
    if not source or not head:
        return "UNKNOWN"
    result = git(Path.cwd(), "merge-base", "--is-ancestor", source, head)
    return {0: "ANCESTOR_OR_EQUAL", 1: "NOT_ANCESTOR"}.get(result.returncode, "UNRESOLVED")


def verify(item: tuple) -> list:
    """Hash current bytes and check source and run declarations without disclosing private data."""
    index, row, paths = item
    source, run = row[9:11]
    kind = "revision" if row[-1] == "different source revision" else "external"
    state = "UNRESOLVED_PATH" if not paths else "AMBIGUOUS_PATH"
    digest = ""
    size = ""
    src_check = "UNKNOWN"
    run_check = "UNKNOWN"
    if len(paths) == 1:
        path = paths[0]
        try:
            assert path.resolve().is_relative_to((ROOT / row[0]).resolve())
            before = path.stat()
            size = before.st_size
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            state = "MATCH" if [str(size), digest] == row[6:8] else "MISMATCH"
            if path.suffix.lower() == ".json":
                try:
                    doc = json.loads(path.read_bytes())
                    if isinstance(doc, dict):
                        declared = {doc[k] for k in SOURCE_FIELDS
                                    if re.fullmatch("[0-9a-f]{40}", str(doc.get(k)))}
                        if source:
                            src_check = "MATCH" if declared == {source} else "CHECK_DECLARATION"
                        elif declared:
                            src_check = "UNBOUND_DECLARATION"
                        if run:
                            run_check = "MATCH" if doc.get("run_id") == run else "CHECK_DECLARATION"
                        elif doc.get("run_id"):
                            run_check = "UNBOUND_DECLARATION"
                except (UnicodeError, ValueError, RecursionError):
                    run_check = src_check = "INVALID_JSON"
            if path.stat().st_mtime_ns != before.st_mtime_ns:
                state = "CHANGED_DURING_READ"
        except FileNotFoundError:
            state = "MISSING"
        except (OSError, AssertionError):
            state = "INACCESSIBLE"
    return [f"V7-{index}", kind, row[0], row[6], size, row[7], digest, state, row[2], source,
            src_check, ancestry(source, row[2]), ancestry(source, BASE), run, run_check]


def main() -> None:
    """Print counts and write a fresh CSV only."""
    inventory = read_table("WORKSPACE_INVENTORY.csv")
    external = read_table("EXTERNAL_ARTIFACTS.csv")[1:]
    entries = {i: r for i, r in enumerate(inventory, 1) if r[-1] == "different source revision"}
    assert len(entries) == 181 and len(external) == 8743
    for entry in external:
        index = int(entry[0].removeprefix("V7-"))
        row = inventory[index - 1]
        assert index not in entries and entry[1:6] == [row[0]+"/"+row[4], *row[6:8], row[10], row[9]]
        entries[index] = row
    for env in ("false", "true"):
        work = ROOT / "DACN_NCKH/.tools" / f"fix4-clean-30239cc1-autocrlf-{env}"
        for args in [("rev-parse", "HEAD"), ("status", "--short", "-z", "-uall"),
                     ("diff", "--cached", "--name-status", "--no-renames"),
                     ("diff", "--name-status", "--no-renames")]:
            result = git(work, *args)
            result.check_returncode()
            data = result.stdout
            if args[0] == "status":
                counts = Counter(x[:2] for x in data.split(b"\0") if x)
            elif args[0] == "diff":
                counts = Counter(x[:1] for x in data.splitlines())
            else:
                counts = data.strip()
            print(env, args, counts, hashlib.sha256(data).hexdigest(), flush=True)
    paths = resolve(entries)
    with ThreadPoolExecutor(4) as workers:
        results = list(workers.map(verify, ((i, r, paths[i]) for i, r in entries.items())))
    for group in ("revision", "external"):
        for col in (7, 10, 11, 12, 14):
            print(group, col, Counter(r[col] for r in results if r[1] == group))
    output = Path("reports/audits/final_closure_v7_1/ARTIFACT_RECONCILIATION.csv")
    with output.open("x", newline="", encoding="utf8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("Artifact ID|Group|Workspace|V7 size|Observed size|V7 SHA256|Observed SHA256|Bytes|V7 checkout|Source SHA|Source field|Source vs checkout|Source vs integration V7|Run ID|Run field".split("|"))
        writer.writerows(results)


if __name__ == "__main__":
    main()
```

```python
"""Recover additional run fields only from hash-matched, non-private metadata."""

import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

path = Path("reports/audits/final_closure_v7_1/ARTIFACT_RECONCILIATION.csv")
table = list(csv.reader(path.open(encoding="utf8")))
inventory = list(csv.reader(Path("reports/audits/final_closure/WORKSPACE_INVENTORY.csv").open(encoding="utf8")))
base = "f918eb0eeee177fea0433525fc90c9ecefdf1bb9"
for row in table[1:]:
    entry = inventory[int(row[0][3:])-1]
    if row[1] == "revision":
        rel = entry[4]
    elif entry[4] == "local/badf7a01dc2fb53380e0d6c0.json":
        rel = "deliverables/week8/validation/TELEGRAM_RECEIPT.json"
        assert hashlib.sha256(rel.encode()).hexdigest()[:24] in entry[4]
    else:
        continue
    blob = (Path("D:/workspace") / row[2] / rel).read_bytes()
    assert hashlib.sha256(blob).hexdigest() == row[5] == row[6]
    doc = json.loads(blob)
    if row[1] == "external":
        source = doc["source_sha"]
        assert len(source) == 40 and int(source, 16)
        row[9:11] = [source, "RECOVERED"]
        for i, head in [(11, row[8]), (12, base)]:
            result = subprocess.run(["git", "merge-base", "--is-ancestor", source, head])
            assert result.returncode in (0, 1)
            row[i] = "NOT_ANCESTOR" if result.returncode else "ANCESTOR_OR_EQUAL"
    if not row[13]:
        for field in ("run_id", "evaluation_run_id"):
            if doc.get(field):
                row[13:15] = [doc[field], "RECOVERED_"+field]
                break
for group in ("revision", "external"):
    for i in (10, 11, 12, 13, 14):
        print(group, i, Counter(r[i] for r in table[1:] if r[1] == group))
with path.open("w", encoding="utf8", newline="") as output:
    csv.writer(output, lineterminator="\n").writerows(table)
```
