
import logging
import time
from pathlib import Path

import pytest
from watchdog.events import FileCreatedEvent

from handlers.event_handler import FolderMonitorEventHandler
from services.file_validator import FileStabilityError
from services.file_validator import is_file_stable as original_stability_check

@pytest.fixture
def categories():
    return {
        "Documents": [".pdf", ".txt"],
        "Images": [".jpg", ".png"],
    }


@pytest.fixture
def handler(tmp_path, categories):
    destination = tmp_path / "processed"

    instance = FolderMonitorEventHandler(
        destination_dir=destination,
        categories=categories,
    )

    instance.start_worker()

    yield instance

    instance.stop_worker()


def wait_for_condition(condition, timeout=5):
    """Wait until a condition becomes true or timeout expires."""

    start = time.monotonic()

    while time.monotonic() - start < timeout:
        if condition():
            return True

        time.sleep(0.05)

    return False


def test_created_event_queues_file(handler, tmp_path):
    file_path = tmp_path / "sample.pdf"
    file_path.write_text("PDF content")

    event = FileCreatedEvent(str(file_path))

    handler.on_created(event)

    assert wait_for_condition(
        lambda: (handler.destination_dir / "Documents" / "sample.pdf").exists()
    )


def test_duplicate_event_is_not_queued(handler, tmp_path):
    file_path = tmp_path / "duplicate.pdf"
    file_path.write_text("PDF content")

    event = FileCreatedEvent(str(file_path))

    handler.on_created(event)
    handler.on_created(event)

    assert handler.file_queue.qsize() <= 1


def test_unsupported_file_is_not_moved(handler, tmp_path):
    file_path = tmp_path / "archive.zip"
    file_path.write_text("Archive content")

    event = FileCreatedEvent(str(file_path))

    handler.on_created(event)

    assert wait_for_condition(
        lambda: file_path.resolve() in handler.completed_paths
    )

    assert file_path.exists()


def test_directory_event_is_ignored(handler, tmp_path):
    directory = tmp_path / "new_folder"
    directory.mkdir()

    event = FileCreatedEvent(str(directory))
    event.is_directory = True

    handler.on_created(event)

    assert handler.file_queue.empty()


def test_multiple_files_are_processed(handler, tmp_path):
    file_one = tmp_path / "one.pdf"
    file_two = tmp_path / "two.jpg"

    file_one.write_text("PDF content")
    file_two.write_text("Image content")

    handler.on_created(FileCreatedEvent(str(file_one)))
    handler.on_created(FileCreatedEvent(str(file_two)))

    assert wait_for_condition(
        lambda: (
            (handler.destination_dir / "Documents" / "one.pdf").exists()
            and
            (handler.destination_dir / "Images" / "two.jpg").exists()
        )
    )


def test_failed_processing_is_logged(handler, tmp_path, monkeypatch, caplog):
    file_path = tmp_path / "failure.pdf"
    file_path.write_text("PDF content")

    def raise_error(*args, **kwargs):
        raise OSError("Simulated processing failure")

    monkeypatch.setattr(
        "handlers.event_handler.is_file_stable",
        raise_error,
    )

    with caplog.at_level(logging.ERROR, logger="folder_monitor"):
        handler.on_created(FileCreatedEvent(str(file_path)))

        assert wait_for_condition(
            lambda: "Simulated processing failure" in caplog.text
        )

    assert file_path.exists()



def test_failed_file_is_retried(handler, tmp_path, monkeypatch):
    file_path = tmp_path / "retry.pdf"
    file_path.write_text("PDF content")

    attempts = {"count": 0}

    def temporary_failure(*args, **kwargs):
        attempts["count"] += 1

        if attempts["count"] == 1:
            raise FileStabilityError("Temporary failure")

        # Override existing keyword arguments instead of
        # passing duplicate keyword arguments.
        kwargs.update({
            "check_interval": 0.01,
            "stable_checks": 2,
            "timeout": 2,
        })

        return original_stability_check(*args, **kwargs)

    handler.max_retries = 2
    handler.retry_delay = 0.01

    monkeypatch.setattr(
        "handlers.event_handler.is_file_stable",
        temporary_failure,
    )

    handler.on_created(FileCreatedEvent(str(file_path)))

    destination = (
        handler.destination_dir / "Documents" / "retry.pdf"
    )

    assert wait_for_condition(lambda: destination.exists())

    assert attempts["count"] == 2
    assert not file_path.exists()


def test_completed_file_is_not_processed_again(handler, tmp_path):
    file_path = tmp_path / "completed.pdf"
    file_path.write_text("PDF content")

    event = FileCreatedEvent(str(file_path))

    handler.on_created(event)

    destination = (
        handler.destination_dir / "Documents" / "completed.pdf"
    )

    assert wait_for_condition(lambda: destination.exists())

    # Simulate another event for the same original path.
    handler.on_created(event)

    assert file_path.resolve() in handler.completed_paths
    assert handler.file_queue.empty()


def test_retry_limit_is_respected(handler, tmp_path, monkeypatch):
    file_path = tmp_path / "failure.pdf"
    file_path.write_text("PDF content")

    attempts = {"count": 0}

    def always_fail(*args, **kwargs):
        attempts["count"] += 1
        raise FileStabilityError("Persistent failure")

    handler.max_retries = 2
    handler.retry_delay = 0.01

    monkeypatch.setattr(
        "handlers.event_handler.is_file_stable",
        always_fail,
    )

    handler.on_created(FileCreatedEvent(str(file_path)))

    assert wait_for_condition(
        lambda: file_path.resolve() not in handler.pending_paths
        and attempts["count"] == 3
    )

    assert attempts["count"] == 3
    assert file_path.exists()
