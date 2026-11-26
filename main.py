
import logging
import time
from pathlib import Path

from services.folder_observer import FolderObserver
from utils.config_loader import load_config, ConfigurationError
from utils.logger import setup_logger


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config" / "config.json"
LOG_DIR = BASE_DIR / "logs"

logger = logging.getLogger("folder_monitor")


def main() -> None:
    """Start the automated folder monitoring application."""

    setup_logger(LOG_DIR)

    print("\n====================================")
    print("   AUTOMATED FOLDER MONITOR")
    print("====================================\n")

    try:
        # Load application configuration.
        config = load_config(CONFIG_PATH)
        categories = config["categories"]

        # Get incoming directory from the user.
        incoming_input = input(
            "Enter the folder path to monitor: "
        ).strip()

        if not incoming_input:
            print("Folder path cannot be empty.")
            return

        incoming_dir = Path(
            incoming_input
        ).expanduser().resolve()

        if not incoming_dir.exists():
            raise FileNotFoundError(
                f"Folder does not exist: {incoming_dir}"
            )

        if not incoming_dir.is_dir():
            raise NotADirectoryError(
                f"Path is not a directory: {incoming_dir}"
            )

        # Create destination as a sibling of incoming.
        destination_dir = (
            incoming_dir.parent
            / f"{incoming_dir.name}_processed"
        )

        # Initialize folder observer.
        monitor = FolderObserver(
            incoming_dir=incoming_dir,
            destination_dir=destination_dir,
            categories=categories,
        )

        try:
            monitor.start()

            print("\nMonitoring is now active.")
            print(f"Incoming folder : {incoming_dir}")
            print(f"Processed folder: {destination_dir}")
            print("\nPress CTRL+C to stop monitoring.\n")

            logger.info("Application started successfully.")

            while True:
                time.sleep(1)

        except KeyboardInterrupt:
            print("\nStopping folder monitor...")
            logger.info("Shutdown requested by user.")

        finally:
            monitor.stop()

    except (ConfigurationError, OSError, ValueError) as exc:
        logger.error("Application startup failed: %s", exc)
        print(f"\nError: {exc}")

    except Exception:
        logger.exception("Unexpected application error.")
        print("\nAn unexpected error occurred. Check logs/application.log.")


if __name__ == "__main__":
    main()
