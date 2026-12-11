from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
tracked = ("scripts/train_benchmarks.py", "scripts/verify_week7_rtsp_metrics.py",
           "scripts/week6/run_export_parity_and_bench.py", "tests/test_week6_export_parity_unit.py")
rules = {
    "GitHub token": r"\b(?:gh[pousr]_[a-zA-Z0-9]{24,}|github_pat_[a-zA-Z0-9_]{30,})",
    "Private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "Credential-bearing URL": r"(?:rtsps?|https?)://[^\s/<>\"']+:[^\s/<>\"']+@",
    "Cloud access key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "Telegram bot token": r"\b\d{7,14}:[A-Za-z0-9_-]{30,}\b",
}
artifacts = [p for p in root.rglob("*") if p.is_file() and "scratch" not in p.relative_to(root).parts]
for p in (*map(Path, tracked), *artifacts):
    b = p.read_bytes()
    s = b.decode("utf-16") if b.startswith((b"\xff\xfe", b"\xfe\xff")) else b.decode("utf-8-sig", errors="replace")
    for name, pattern in rules.items():
        if re.search(pattern, s):
            print(f"{p}: {name}")
            raise SystemExit(1)
    if p in artifacts and p.suffix.lower() in {".pt", ".onnx", ".bin", ".mp4", ".avi", ".db", ".whl"}:
        print(f"Unexpected binary or data in evidence: {p}")
        raise SystemExit(1)
print(f"Checked {len(artifacts)} evidence files and {len(tracked)} edited source files")

