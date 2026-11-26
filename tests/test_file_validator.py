
import pytest

from services.file_validator import (
    is_file_stable,
    FileStabilityError
)

from pathlib import Path

from services.file_validator import is_file_stable


def test_stable_file(tmp_path):

    file_path = tmp_path / "document.pdf"

    file_path.write_text(
        "Sample document content",
        encoding="utf-8"
    )

    result = is_file_stable(
        file_path,
        check_interval=0.01,
        stable_checks=3,
        timeout=2
    )

    assert result is True


def test_missing_file(tmp_path):

    file_path = tmp_path / "missing.pdf"

    with pytest.raises(FileStabilityError):
        is_file_stable(
            file_path,
            check_interval=0.01,
            timeout=1
        )


def test_directory_instead_of_file(tmp_path):

    directory = tmp_path / "documents"
    directory.mkdir()

    with pytest.raises(FileStabilityError):
        is_file_stable(directory)


def test_invalid_check_interval(tmp_path):

    file_path = tmp_path / "document.pdf"
    file_path.write_text("content")

    with pytest.raises(ValueError):
        is_file_stable(
            file_path,
            check_interval=0
        )


def test_invalid_stable_checks(tmp_path):

    file_path = tmp_path / "document.pdf"
    file_path.write_text("content")

    with pytest.raises(ValueError):
        is_file_stable(
            file_path,
            stable_checks=1
        )


def test_invalid_timeout(tmp_path):

    file_path = tmp_path / "document.pdf"
    file_path.write_text("content")

    with pytest.raises(ValueError):
        is_file_stable(
            file_path,
            timeout=0
        )


def test_file_stability_timeout(tmp_path):

    file_path = tmp_path / "document.pdf"
    file_path.write_text("content")

    with pytest.raises(FileStabilityError):
        is_file_stable(
            file_path,
            check_interval=0.05,
            stable_checks=10,
            timeout=0.12
        )





def test_permission_error_is_retried(tmp_path, monkeypatch):
    file_path = tmp_path / "sample.pdf"
    file_path.write_text("Sample content")

    original_stat = Path.stat
    attempts = {"count": 0}

    def temporary_permission_error(self, *args, **kwargs):
        if self == file_path and attempts["count"] == 0:
            attempts["count"] += 1
            raise PermissionError("Temporary access denied")

        return original_stat(self, *args, **kwargs)

    monkeypatch.setattr(
        Path,
        "stat",
        temporary_permission_error,
    )

    result = is_file_stable(
        file_path,
        check_interval=0.01,
        stable_checks=2,
        timeout=2,
    )

    assert result is True
    assert attempts["count"] == 1
