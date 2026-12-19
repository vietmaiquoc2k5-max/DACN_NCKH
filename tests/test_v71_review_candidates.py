"""Review exports cannot replace a prior worksheet or traverse its directory."""
import pytest

from scripts import prepare_week6_validation_negative_review as review


def test_preserve_existing_csv(tmp_path):
    path = tmp_path / "existing.csv"
    path.write_bytes(b"retained")
    with pytest.raises(FileExistsError):
        review.atomic_write_csv(path, [], ["id"])
    assert path.read_bytes() == b"retained"


def test_invalid_video_id_does_not_create_workdir(tmp_path):
    split = tmp_path / "split.csv"
    split.write_text("video_id,split,category\n../NEG_01,val,neg\n")
    with pytest.raises(ValueError, match="Invalid validation ID"):
        review.prepare_validation_negative_review(split, tmp_path / "none", tmp_path, tmp_path / "candidate")
    assert not (tmp_path / "candidate").exists()


def test_canonical_directory_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "ROOT", tmp_path)
    split = tmp_path / "split.csv"
    split.write_text("video_id,split,category\nVN_NEG_01,val,neg\n")
    with pytest.raises(PermissionError):
        review.prepare_validation_negative_review(split, tmp_path / "none", tmp_path, tmp_path / "runs/audits/week6")


def test_reject_relative_source_escape(tmp_path):
    split = tmp_path / "split.csv"
    split.write_text("video_id,split,category\nVN_NEG_01,val,neg\n")
    manifest = tmp_path / "data.json"
    manifest.write_text('{"videos":[{"video_id":"VN_NEG_01","filename":"../escape.mp4"}]}')
    with pytest.raises(ValueError, match="Unsafe source"):
        review.prepare_validation_negative_review(split, manifest, tmp_path, tmp_path / "candidate")
