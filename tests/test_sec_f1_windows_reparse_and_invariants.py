"""Additive unit tests for Windows NTFS reparse-point/junction rejection in SEC-F1.

NOTE: These are strictly UNIT/MOCK tests verifying _is_symlink_or_reparse_point()
and _open_media_file() / verify_media_sha256() handling of FILE_ATTRIBUTE_REPARSE_POINT
and IO_REPARSE_TAG_MOUNT_POINT metadata. They do NOT substitute for OS-level
Windows junction or POSIX kernel verification.
"""
from __future__ import annotations

import errno
import hashlib
import os
import stat
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import scripts.validate_week6_gate as validator


def _fake_lstat(mode: int, *, file_attrs: int = 0, reparse_tag: int = 0, dev: int = 1, ino: int = 100):
    return SimpleNamespace(
        st_mode=mode,
        st_file_attributes=file_attrs,
        st_reparse_tag=reparse_tag,
        st_dev=dev,
        st_ino=ino,
        st_size=12,
        st_mtime_ns=1,
        st_ctime_ns=1,
    )


def test_is_symlink_or_reparse_point_detects_ntfs_junction_even_when_s_islnk_false():
    # On Python 3.10 Windows, NTFS directory junctions have S_IFDIR (not S_IFLNK)
    # with FILE_ATTRIBUTE_REPARSE_POINT (0x400) and IO_REPARSE_TAG_MOUNT_POINT (0xA0000003).
    junction_info = _fake_lstat(
        stat.S_IFDIR | 0o755,
        file_attrs=getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400),
        reparse_tag=getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )
    assert stat.S_ISLNK(junction_info.st_mode) is False
    assert validator._is_symlink_or_reparse_point(junction_info) is True

    plain_dir = _fake_lstat(stat.S_IFDIR | 0o755, file_attrs=0, reparse_tag=0)
    assert validator._is_symlink_or_reparse_point(plain_dir) is False


def test_open_media_file_nt_rejects_parent_directory_reparse_point(tmp_path: Path, monkeypatch):
    approved = tmp_path / "datasets" / "negative_videos"
    sub = approved / "junction_sub"
    sub.mkdir(parents=True)
    media = sub / "clip.mp4"
    media.write_bytes(b"regular-data")

    real_lstat = os.lstat

    def fake_lstat(path_str):
        if Path(path_str) == sub:
            return _fake_lstat(
                stat.S_IFDIR | 0o755,
                file_attrs=getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400),
                reparse_tag=getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
            )
        return real_lstat(path_str)

    monkeypatch.setattr(validator, "_media_platform_name", lambda: "nt")
    monkeypatch.setattr(validator.os, "lstat", fake_lstat)

    with pytest.raises(OSError) as exc_info:
        validator._open_media_file(media, approved)
    assert exc_info.value.errno == errno.ELOOP


def test_verify_media_sha256_rejects_approved_root_reparse_point(tmp_path: Path, monkeypatch):
    approved = tmp_path / "datasets" / "negative_videos"
    approved.mkdir(parents=True)
    media = approved / "clip.mp4"
    payload = b"media-payload"
    media.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()

    real_lstat = os.lstat
    resolved_root = approved.resolve(strict=True)

    def fake_lstat(path_str):
        if Path(path_str) == resolved_root:
            return _fake_lstat(
                stat.S_IFDIR | 0o755,
                file_attrs=getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400),
                reparse_tag=getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
            )
        return real_lstat(path_str)

    monkeypatch.setattr(validator.os, "lstat", fake_lstat)
    result = validator.verify_media_sha256(str(media), approved, digest, digest, repo_root=tmp_path)
    assert result["status"] == "INVALID_ROOT"
    assert result["sha256"] is None
