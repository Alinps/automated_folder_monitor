
import pytest

from services.folder_observer import FolderObserver


@pytest.fixture
def categories():
    return {
        "Documents": [".pdf", ".txt"],
        "Images": [".jpg", ".png"],
    }

@pytest.fixture
def folder_observer(tmp_path, categories):
    incoming = tmp_path / "incoming"
    destination = tmp_path / "processed"

    incoming.mkdir()

    return FolderObserver(
        incoming,
        destination,
        categories,
    )


def test_valid_directories(tmp_path, categories):
    incoming = tmp_path / "incoming"
    destination = tmp_path / "processed"

    incoming.mkdir()

    monitor = FolderObserver(
        incoming,
        destination,
        categories,
    )

    monitor.validate_directories()


def test_missing_incoming_directory(tmp_path, categories):
    incoming = tmp_path / "missing"
    destination = tmp_path / "processed"

    monitor = FolderObserver(
        incoming,
        destination,
        categories,
    )

    with pytest.raises(FileNotFoundError):
        monitor.validate_directories()


def test_incoming_path_is_file(tmp_path, categories):
    incoming = tmp_path / "incoming.txt"
    incoming.write_text("test")

    destination = tmp_path / "processed"

    monitor = FolderObserver(
        incoming,
        destination,
        categories,
    )

    with pytest.raises(NotADirectoryError):
        monitor.validate_directories()


def test_same_source_and_destination(tmp_path, categories):
    incoming = tmp_path / "incoming"
    incoming.mkdir()

    monitor = FolderObserver(
        incoming,
        incoming,
        categories,
    )

    with pytest.raises(ValueError):
        monitor.validate_directories()


def test_destination_inside_incoming(tmp_path, categories):
    incoming = tmp_path / "incoming"
    destination = incoming / "processed"

    incoming.mkdir()

    monitor = FolderObserver(
        incoming,
        destination,
        categories,
    )

    with pytest.raises(ValueError):
        monitor.validate_directories()


def test_start_does_not_start_twice(folder_observer, monkeypatch):
    start_calls = {"count": 0}

    def mock_start():
        start_calls["count"] += 1

    monkeypatch.setattr(
        folder_observer.observer,
        "start",
        mock_start,
    )

    monkeypatch.setattr(
        folder_observer.event_handler,
        "start_worker",
        lambda: None,
    )

    folder_observer.start()
    folder_observer.start()

    assert start_calls["count"] == 1
    assert folder_observer._started is True


def test_start_failure_stops_worker(folder_observer, monkeypatch):
    worker_stop_calls = {"count": 0}

    def mock_observer_start():
        raise RuntimeError("Observer startup failed")

    def mock_worker_stop():
        worker_stop_calls["count"] += 1

    monkeypatch.setattr(
        folder_observer.observer,
        "start",
        mock_observer_start,
    )

    monkeypatch.setattr(
        folder_observer.event_handler,
        "start_worker",
        lambda: None,
    )

    monkeypatch.setattr(
        folder_observer.event_handler,
        "stop_worker",
        mock_worker_stop,
    )

    with pytest.raises(RuntimeError, match="Observer startup failed"):
        folder_observer.start()

    assert worker_stop_calls["count"] == 1
    assert folder_observer._started is False


def test_stop_can_be_called_multiple_times(folder_observer, monkeypatch):
    worker_stop_calls = {"count": 0}

    monkeypatch.setattr(
        folder_observer.event_handler,
        "stop_worker",
        lambda: worker_stop_calls.update(
            count=worker_stop_calls["count"] + 1
        ),
    )

    folder_observer.stop()
    folder_observer.stop()

    assert worker_stop_calls["count"] == 2
    assert folder_observer._started is False