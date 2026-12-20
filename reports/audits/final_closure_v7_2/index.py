"""Index staged Git bytes. Exclude self-references and future Actions runs."""
import hashlib
import json
import subprocess
from pathlib import Path

root = Path("reports/audits/final_closure_v7_2")
index = root / "GITHUB_EVIDENCE_INDEX.json"
sums = root / "ARTIFACT_SHA256SUMS.txt"


def git(*args: str) -> bytes:
    """Read staged content without CRLF conversions."""
    return subprocess.check_output(["git", *args])


def main() -> None:
    """Include all changed artifacts and sources since the baseline."""
    entries = {}
    for name in git("diff", "--cached", "--name-only", "9fb69021").decode().splitlines():
        if Path(name) not in (index, sums):
            entries[name] = hashlib.sha256(git("show", ":" + name)).hexdigest()
    data = dict(branch="integration/firewatch-final-closure-20261218",
                parent=git("rev-parse", "HEAD").decode().strip(),
                ci="https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions?query=branch%3Aintegration%2Ffirewatch-final-closure-20261218",
                sha256=entries)
    index.write_bytes((json.dumps(data, indent=2) + "\n").encode())
    entries[index.as_posix()] = hashlib.sha256(index.read_bytes()).hexdigest()
    sums.write_bytes("".join(f"{v}  {k}\n" for k, v in sorted(entries.items())).encode())


if __name__ == "__main__":
    main()
