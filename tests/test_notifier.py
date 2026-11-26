
from utils.notifier import (
    notify_file_processed,
    notify_unsupported_file,
    notify_processing_error
)


def test_success_notification(capsys):

    notify_file_processed(
        "invoice.pdf",
        "processed/Documents/invoice.pdf"
    )

    captured = capsys.readouterr()

    assert "[NOTIFICATION]" in captured.out

    assert "invoice.pdf" in captured.out


def test_unsupported_notification(capsys):

    notify_unsupported_file("archive.zip")

    captured = capsys.readouterr()

    assert "[WARNING]" in captured.out

    assert "archive.zip" in captured.out


def test_error_notification(capsys):

    error = PermissionError("Permission denied")

    notify_processing_error(
        "invoice.pdf",
        error
    )

    captured = capsys.readouterr()

    assert "[ERROR]" in captured.out

    assert "Permission denied" in captured.out
