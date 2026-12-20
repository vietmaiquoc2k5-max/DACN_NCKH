"""Summarize locally verified V7.1 rows and inspect run neighbors without loading pickles."""
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

OUT = Path(__file__).parent
BASE = "9fb6902157b1bc61a1aa210264f8bb2b11663d8d"
W6 = "fa705cf6"


def git(*args: str) -> str:
    """Read a Git object or working tree."""
    return subprocess.check_output(["git", "--no-optional-locks", *args], encoding="utf8").strip()


def classify(row: list[str]) -> str:
    """Keep byte validation separate from experiment authorization."""
    if row[7] != "MATCH":
        return "MISSING_ARTIFACT"
    if row[1] == "revision":
        return "SOURCE_MISMATCH"
    if not row[9] or not row[13]:
        return "MISSING_RUN_RECEIPT"
    return "BYTE_MATCH_ONLY"


def main() -> None:
    """Publish only anonymous IDs and aggregate checks."""
    with open("../v72verified.csv", encoding="utf8") as stream:
        rows = list(csv.reader(stream))[1:]
    assert len({r[0] for r in rows}) == len(rows) == 8924
    assert all(r[5] == r[6] and r[3] == r[4] for r in rows)
    with (OUT / "ARTIFACT_PROVENANCE_MATRIX.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["id", "group", "sha256", "bytes", "source", "run_field", "classification"])
        writer.writerows([r[0], r[1], r[6], r[7], r[9], r[14], classify(r)] for r in rows)
    print(Counter(map(classify, rows)))
    with (OUT / "RUN_SEARCH.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["checkout", "run_folder", "best_sha256", "args", "results_csv", "manifest_count", "binding"])
        for line in git("worktree", "list", "--porcelain").splitlines():
            if not line.startswith("worktree "):
                continue
            path = Path(line[9:])
            print(path.name, git("-C", str(path), "rev-parse", "HEAD"), len(git("-C", str(path), "status", "--short").splitlines()))
            for pt in sorted((path / "runs").rglob("best.pt")):
                run = pt.parents[1]
                tag = run.parent.name if run.name == "fit" else run.name
                if not tag.startswith(("yolo", "run_freeze", "run_full", "baseline", "pilot", "rtdetr")):
                    continue
                writer.writerow([path.name, tag, hashlib.sha256(pt.read_bytes()).hexdigest(),
                                 (run / "args.yaml").exists(), (run / "results.csv").exists(),
                                 len(list(run.glob("*manifest*"))), "MISSING_RUN_RECEIPT"])
    with (OUT / "BRANCH_RECONCILIATION.md").open("w", encoding="utf8") as stream:
        print("# Đối chiếu nhánh\n\nFetch origin. Tích hợp tại", BASE, "trùng remote đầu phiên. [CI V7.1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50438862469) success. Tuần 6 từ dc45de4f đến", git("rev-parse", W6), "chưa merge. Xem CHECKOUT.log cho HEAD và số dòng status.\n", file=stream)
        print("|Commit|Nội dung|Tệp Python|Khuyến nghị|\n|---|---|---:|---|", file=stream)
        for sha in git("rev-list", "--reverse", "dc45de4f.." + W6).splitlines():
            title = git("show", "-s", "--format=%s", sha).replace("|", "/")
            paths = git("diff", "--name-only", sha+"^", sha, "--", "*.py").splitlines()
            action = "Đối chiếu hồ sơ" if not paths else "Rà diff và test riêng trước tích hợp"
            print(f"|[{sha[:8]}](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/{sha})|{title}|{len(paths)}|{action}|", file=stream)
    sums = OUT.parent / "final_closure_v7_1/ARTIFACT_SHA256SUMS.txt"
    for line in sums.read_text().splitlines():
        digest, path = line.split("  ", 1)
        blob = subprocess.check_output(["git", "show", BASE + ":" + path])
        assert hashlib.sha256(blob).hexdigest() == digest, path
    print("V7.1 verified Git blobs", len(sums.read_text().splitlines()))


if __name__ == "__main__":
    main()
