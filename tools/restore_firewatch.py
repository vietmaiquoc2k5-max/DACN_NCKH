"""Recover a trusted local FireWatch archive to a new, separate directory."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.station_backup import restore_copy


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    manifest = restore_copy(args.archive, args.destination)
    print(f"Recovered {manifest['events']} events into {args.destination}. Running station unchanged.")

