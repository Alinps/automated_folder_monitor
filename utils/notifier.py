
import logging

from pathlib import Path


logger = logging.getLogger("folder_monitor")


def notify_file_processed(
    file_path: str | Path,
    destination: str | Path
) -> None:
    """
    Notify the user when a file is successfully processed.

    Args:
        file_path: Original file path.
        destination: Final destination path.
    """

    source = Path(file_path)
    target = Path(destination)

    message = (
        f"Successfully processed: {source.name} "
        f"-> {target}"
    )

    print(f"\n[NOTIFICATION] {message}\n")

    logger.info(message)


def notify_unsupported_file(
    file_path: str | Path
) -> None:
    """
    Notify the user when an unsupported file is detected.
    """

    path = Path(file_path)

    message = f"Unsupported file type: {path.name}"

    print(f"\n[WARNING] {message}\n")

    logger.warning(message)


def notify_processing_error(
    file_path: str | Path,
    error: Exception
) -> None:
    """
    Notify the user when file processing fails.
    """

    path = Path(file_path)

    message = (
        f"Failed to process {path.name}: {error}"
    )

    print(f"\n[ERROR] {message}\n")

    logger.error(message)
