"""Write or verify the Week 6 evidence package SHA-256 list."""
import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIST = "ARTIFACT_SHA256SUMS.txt"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = []
    for item in ROOT.rglob("*"):
        relative = item.relative_to(ROOT)
        if not item.is_file() or relative.parts[0] == "scratch" or relative.as_posix() == LIST:
            continue
        files.append(relative)
    lines = [
        f"{hashlib.sha256((ROOT / path).read_bytes()).hexdigest()}  {path.as_posix()}\n"
        for path in sorted(files, key=Path.as_posix)
    ]
    content = "".join(lines).encode("utf-8")
    digest_list = ROOT / LIST
    if args.check:
        if digest_list.read_bytes() != content:
            raise ValueError("SHA-256 manifest verification failed")
    else:
        with digest_list.open("xb") as output:
            output.write(content)
    print(f"{len(files)} artifacts {'verified' if args.check else 'hashed'}")


if __name__ == "__main__":
    main()

