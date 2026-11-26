
import logging
import queue
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler

from services.file_validator import (
    is_file_stable,
    FileStabilityError,
)
from services.file_organizer import (
    organize_file,
    FileOrganizationError,
)
from utils.notifier import (
    notify_file_processed,
    notify_unsupported_file,
    notify_processing_error,
)

logger = logging.getLogger("folder_monitor")


class FolderMonitorEventHandler(FileSystemEventHandler):
    """Handle filesystem events and process newly created files."""

    def __init__(
        self,
        destination_dir: str | Path,
        categories: dict[str, list[str]],
        max_retries: int = 2,
        retry_delay: float = 2.0,
    ) -> None:
        super().__init__()

        if max_retries < 0:
            raise ValueError("max_retries cannot be negative.")

        if retry_delay < 0:
            raise ValueError("retry_delay cannot be negative.")

        self.destination_dir = Path(destination_dir)
        self.categories = categories

        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self.file_queue: queue.Queue[Path | None] = queue.Queue()

        self.pending_paths: set[Path] = set()
        self.completed_paths: set[Path] = set()
        self.retry_counts: dict[Path, int] = {}

        self.lock = threading.Lock()
        self.worker_thread: threading.Thread | None = None

        self.shutdown_event = threading.Event()
        self._worker_stopping = False

    def on_created(self, event) -> None:
        """Handle newly created filesystem objects."""

        if event.is_directory:
            return

        self._enqueue_file(event.src_path)

    def _enqueue_file(self, file_path: str | Path) -> None:
        """Add a file to the queue without duplicates."""

        path = Path(file_path).resolve()

        with self.lock:
            # Reject new events during shutdown.
            if self.shutdown_event.is_set():
                logger.warning(
                    "Ignoring file event during shutdown: %s",
                    path,
                )
                return

            if path in self.pending_paths:
                logger.debug("File already pending: %s", path)
                return

            if path in self.completed_paths:
                logger.debug("File already processed: %s", path)
                return

            self.pending_paths.add(path)

            # Queue insertion happens inside the lock to prevent
            # a race with shutdown initiation.
            self.file_queue.put(path)

        logger.info("New file detected and queued: %s", path)

    def start_worker(self) -> None:
        """Start the background processing worker."""

        with self.lock:
            if self.worker_thread and self.worker_thread.is_alive():
                logger.warning("Worker thread is already running.")
                return

            self.shutdown_event.clear()
            self._worker_stopping = False

            self.worker_thread = threading.Thread(
                target=self._worker_loop,
                name="file-processing-worker",
                daemon=True,
            )

            self.worker_thread.start()

        logger.info("File-processing worker started.")

    def _worker_loop(self) -> None:
        """Process queued files and retry temporary failures."""

        while True:
            file_path = self.file_queue.get()

            try:
                if file_path is None:
                    logger.info("Worker received shutdown signal.")
                    return

                success = self._process_file(file_path)

                if success:
                    with self.lock:
                        self.completed_paths.add(file_path)
                        self.pending_paths.discard(file_path)
                        self.retry_counts.pop(file_path, None)

                    continue

                with self.lock:
                    attempts = self.retry_counts.get(file_path, 0) + 1
                    self.retry_counts[file_path] = attempts

                if (
                    attempts <= self.max_retries
                    and not self.shutdown_event.is_set()
                    and file_path.exists()
                ):
                    logger.warning(
                        "Retrying %s (attempt %s of %s)",
                        file_path,
                        attempts,
                        self.max_retries,
                    )

                    # Wait interruptibly so shutdown does not have
                    # to wait for the entire retry delay.
                    if self.shutdown_event.wait(
                        self.retry_delay * attempts
                    ):
                        logger.warning(
                            "Skipping retry because shutdown was requested: %s",
                            file_path,
                        )
                    else:
                        with self.lock:
                            if not self.shutdown_event.is_set():
                                self.file_queue.put(file_path)
                                continue

                logger.error(
                    "File processing failed or retry limit reached: %s",
                    file_path,
                )

                with self.lock:
                    self.pending_paths.discard(file_path)
                    self.retry_counts.pop(file_path, None)

            finally:
                # Every queue item, including the shutdown sentinel,
                # must be acknowledged.
                self.file_queue.task_done()

    def _process_file(self, file_path: Path) -> bool:
        """
        Check stability and organize a file.

        Returns True when processing is complete.
        Returns False when processing should be retried.
        """

        try:
            if not file_path.exists() or not file_path.is_file():
                logger.warning("File no longer exists: %s", file_path)
                return True

            is_file_stable(
                file_path,
                check_interval=1.0,
                stable_checks=3,
                timeout=60.0,
            )

            destination = organize_file(
                file_path,
                self.destination_dir,
                self.categories,
            )

            if destination is None:
                notify_unsupported_file(file_path)
                return True

            notify_file_processed(file_path, destination)

            return True

        except (FileStabilityError, FileOrganizationError) as exc:
            notify_processing_error(file_path, exc)
            return False

        except Exception as exc:
            logger.exception(
                "Unexpected error while processing %s",
                file_path,
            )

            notify_processing_error(file_path, exc)
            return False

    def stop_worker(self) -> None:
        """Drain the queue and stop the worker gracefully."""

        with self.lock:
            if not self.worker_thread:
                logger.info("Worker thread was never started.")
                return

            if not self.worker_thread.is_alive():
                logger.info("Worker thread is already stopped.")
                return

            if self._worker_stopping:
                logger.info("Worker shutdown is already in progress.")
                return

            self._worker_stopping = True
            self.shutdown_event.set()

        logger.info(
            "Waiting for queued files to finish processing..."
        )

        try:
            # Wait for all existing queue items to be acknowledged.
            self.file_queue.join()

            # The queue is now empty. Send the shutdown sentinel.
            self.file_queue.put(None)

            # Wait until the worker consumes the sentinel and exits.
            self.worker_thread.join()

            logger.info("File-processing worker stopped successfully.")

        except Exception:
            logger.exception("Error during worker shutdown.")
            raise
