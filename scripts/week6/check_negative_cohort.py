"""Read-only source and signature preflight. Does not activate a cohort."""
import argparse
import json
from pathlib import Path

from src.week6_cohort import from_context, load, research_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--research-root", required=True, type=Path)
    parser.add_argument("--signed-context", required=True, type=Path)
    args = parser.parse_args()
    root = args.research_root.resolve(strict=True)
    context = load(research_file(root, args.signed_context))
    print(json.dumps(from_context(root, context), indent=2))


if __name__ == "__main__":
    main()
