"""Read-only checks against the audited baseline and its configured model."""
from pathlib import Path
import hashlib
import json
import subprocess

BASE = "323fc98921dfe0d7aeebbad73e043d752215ee8f"
op = Path("configs/runtime/week7_baseline_provisional.json")
gate = Path("deliverables/week8/validation/FINAL_RELEASE_GATE.json")
gt = Path("data/ground_truth")
for path in (op, gate, gt, Path("src/temporal_verifier.py")):
    subprocess.run(["git", "diff", "--exit-code", BASE, "--", path.as_posix()], check=True)
    if path.is_file():
        print(path, hashlib.sha256(path.read_bytes()).hexdigest())
model = json.loads(op.read_bytes())["model"]
checkpoint = Path(model["checkpoint_path"])
actual = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
print(checkpoint, actual)
assert actual == model["sha256"]
for line in (gt/"checksums_v1.1.sha256").read_text().splitlines():
    if line and not line.startswith("#"):
        expected, name = line.split()
        actual = hashlib.sha256((gt/name).read_bytes()).hexdigest()
        print(name, actual)
        assert expected == actual
verdicts = json.loads(gate.read_bytes())["verdicts"]
print(verdicts)
assert verdicts["scientific_acceptance"] == "BLOCKED"
