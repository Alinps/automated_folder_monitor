
import logging
import shutil
import threading
from pathlib import Path

from services.file_classifier import classify_file

logger = logging.getLogger("folder_monitor")

# Protect destination filename allocation and movement
# when multiple threads use this module.
_file_move_lock = threading.Lock()


class FileOrganizationError(Exception):
    """Raised when file organization fails."""


def get_unique_destination(destination: Path) -> Path:
    """
    Generate a destination path that does not already exist.

    Example:
        report.pdf
        report_1.pdf
        report_2.pdf
    """

    if not destination.exists():
        return destination

    counter = 1

    while True:
        unique_name = (
            f"{destination.stem}_{counter}{destination.suffix}"
        )

        unique_path = destination.with_name(unique_name)

        if not unique_path.exists():
            return unique_path

        counter += 1


def move_file(
    source: str | Path,
    destination: str | Path,
) -> Path:
    """Move a file without overwriting an existing destination."""

    source_path = Path(source)
    destination_path = Path(destination)

    if not source_path.exists():
        raise FileOrganizationError(
            f"Source file does not exist: {source_path}"
        )

    if not source_path.is_file():
        raise FileOrganizationError(
            f"Source path is not a file: {source_path}"
        )

    if destination_path.exists() and destination_path.is_dir():
        raise FileOrganizationError(
            f"Destination is a directory: {destination_path}"
        )

    try:
        with _file_move_lock:
            destination_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            final_destination = get_unique_destination(
                destination_path
            )

            # shutil.move may overwrite a destination if another
            # process creates it after our existence check.
            # Reserve the filename atomically.
            with final_destination.open("xb"):
                pass

            try:
                shutil.move(str(source_path), str(final_destination))

            except Exception:
                # Remove any incomplete destination file created during the move.
                try:
                    if final_destination.exists() or final_destination.is_symlink():
                        final_destination.unlink()

                        logger.warning(
                            "Removed incomplete destination file: %s",
                            final_destination,
                        )

                except OSError:
                    logger.exception(
                        "Failed to clean up incomplete destination: %s",
                        final_destination,
                    )

                raise

        logger.info(
            "File moved successfully: %s -> %s",
            source_path,
            final_destination,
        )

        return final_destination

    except OSError as exc:
        logger.exception(
            "File movement failed: %s -> %s",
            source_path,
            destination_path,
        )

        raise FileOrganizationError(
            f"Unable to move {source_path}: {exc}"
        ) from exc


def organize_file(
    file_path: str | Path,
    destination_dir: str | Path,
    categories: dict[str, list[str]],
) -> Path | None:
    """
    Classify and move a file into its category directory.

    Returns:
        Destination path, or None for unsupported files.
    """

    source_path = Path(file_path)
    destination_path = Path(destination_dir)

    if not source_path.exists():
        raise FileOrganizationError(
            f"Source file does not exist: {source_path}"
        )

    if not source_path.is_file():
        raise FileOrganizationError(
            f"Source path is not a file: {source_path}"
        )

    category = classify_file(source_path, categories)

    if category is None:
        logger.warning(
            "Unsupported file type: %s",
            source_path.name,
        )
        return None

    if (
        not category.strip()
        or category in {".", ".."}
        or "/" in category
        or "\\" in category
    ):
        raise FileOrganizationError(
            f"Invalid category name: {category}"
        )

    category_directory = destination_path / category

    return move_file(
        source_path,
        category_directory / source_path.name,
    )
