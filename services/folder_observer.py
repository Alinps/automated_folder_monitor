
import logging
from pathlib import Path

from watchdog.observers import Observer

from handlers.event_handler import FolderMonitorEventHandler

logger = logging.getLogger("folder_monitor")


class FolderObserver:
    """Manage filesystem monitoring using Watchdog."""

    def __init__(
        self,
        incoming_dir: str | Path,
        destination_dir: str | Path,
        categories: dict[str, list[str]],
    ) -> None:
        self.incoming_dir = Path(incoming_dir).resolve()
        self.destination_dir = Path(destination_dir).resolve()

        self.observer = Observer()

        self.event_handler = FolderMonitorEventHandler(
            destination_dir=self.destination_dir,
            categories=categories,
        )

        self._started = False

    def validate_directories(self) -> None:
        """Validate incoming and destination directories."""

        if not self.incoming_dir.exists():
            raise FileNotFoundError(
                f"Incoming directory does not exist: {self.incoming_dir}"
            )

        if not self.incoming_dir.is_dir():
            raise NotADirectoryError(
                f"Incoming path is not a directory: {self.incoming_dir}"
            )

        if self.incoming_dir == self.destination_dir:
            raise ValueError(
                "Incoming and destination directories cannot be the same."
            )

        if self.incoming_dir in self.destination_dir.parents:
            raise ValueError(
                "Destination directory cannot be inside the incoming directory."
            )

        if not self.incoming_dir.is_dir():
            raise PermissionError(
                f"Cannot access incoming directory: {self.incoming_dir}"
            )

    
    def start(self) -> None:
        """Start monitoring the incoming directory."""

        if self._started or self.observer.is_alive():
            logger.warning("Folder observer is already running.")
            return

        try:
            self.validate_directories()

            self.observer.schedule(
                self.event_handler,
                str(self.incoming_dir),
                recursive=False,
            )

            self.event_handler.start_worker()

            self.observer.start()

            self._started = True

            logger.info(
                "Folder observer started. Monitoring: %s",
                self.incoming_dir,
            )

        except Exception:
            logger.exception("Failed to start folder observer.")

            # Ensure the background worker is stopped if startup fails.
            self.event_handler.stop_worker()

            self._started = False
            raise


    def stop(self) -> None:
        """Stop monitoring and shut down the background worker safely."""

        try:
            if self.observer.is_alive():
                logger.info("Stopping folder observer...")

                self.observer.stop()
                self.observer.join()

        except Exception:
            logger.exception("Error while stopping folder observer.")

        finally:
            # Always attempt to stop the background worker.
            try:
                self.event_handler.stop_worker()
            except Exception:
                logger.exception("Error while stopping the event handler worker.")

            self._started = False

            logger.info("Folder observer shutdown completed.")
