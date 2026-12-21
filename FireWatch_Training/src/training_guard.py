"""Require an operator-pinned permit at FireWatch training entry points."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from ground_truth_studio.integrity_service import sha256


def require_training_permit(operation, output, inputs, parameters, *, resume=False, require_replay=False, dataset_fingerprint=None):
    """Bind a training run to one output, exact inputs and operator-approved parameters."""
    permit_path = os.environ.get("FIREWATCH_TRAINING_PERMIT")
    trusted_sha = os.environ.get("FIREWATCH_TRAINING_PERMIT_SHA256", "")
    if not permit_path or not re.fullmatch(r"[0-9a-f]{64}", trusted_sha):
        raise PermissionError("An operator-pinned FireWatch training permit is required")
    if Path(output).exists() and not resume:
        raise FileExistsError("Training output must be unused")
    try:
        raw = Path(permit_path).read_bytes()
        if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), trusted_sha):
            raise ValueError("permit digest")
        permit = json.loads(raw)
        if (permit["schema"] != "firewatch-training-permit-v1"
                or permit["operation"] != operation
                or permit["parameters"] != parameters
                or permit["output"] != str(Path(output).resolve())
                or permit["resume"] is not resume
                or datetime.fromisoformat(permit["expires_utc"]) <= datetime.now(timezone.utc)
                or not re.fullmatch(r"[0-9a-f]{64}", permit["dataset_fingerprint"])):
            raise ValueError("permit scope")
        if dataset_fingerprint is not None and permit["dataset_fingerprint"] != dataset_fingerprint:
            raise ValueError("dataset fingerprint")
        expected = dict(inputs)
        replay = permit.get("replay_manifest")
        if require_replay:
            if not isinstance(replay, str) or not replay:
                raise ValueError("replay manifest required")
            expected["replay_manifest"] = Path(replay)
        if permit["input_sha256"] != {key: sha256(Path(path)) for key, path in expected.items()}:
            raise ValueError("training input fingerprint")
    except (OSError, TypeError, KeyError, ValueError) as error:
        raise PermissionError("Invalid or out-of-scope FireWatch training permit") from error


def split_fingerprint(root: Path) -> str:
    """Hash physical train and val pairs without opening reserved Test data."""
    digest = hashlib.sha256()
    seen = set()
    for split in ("train", "val"):
        folder = root / split
        images = folder / "images"
        labels = folder / "labels"
        for path in (folder, images, labels):
            if path.resolve() != root.resolve() / path.relative_to(root) or not path.is_dir():
                raise ValueError(f"Missing or redirected {split} data")
        files = sorted(images.iterdir())
        if not files:
            raise ValueError("Empty training or validation split")
        for image in files:
            label = labels / (image.stem + ".txt")
            if image.suffix.lower() not in (".jpg", ".png", ".jpeg"):
                raise ValueError("Unexpected image type")
            for path in (image, label):
                if path.resolve() != root.resolve() / path.relative_to(root) or not path.is_file():
                    raise ValueError("Missing or redirected training input")
                checksum = sha256(path)
                if path == image:
                    if checksum in seen:
                        raise ValueError("Duplicate frame in train/val")
                    seen.add(checksum)
                digest.update(json.dumps([path.relative_to(root).as_posix(), checksum]).encode())
    return digest.hexdigest()
