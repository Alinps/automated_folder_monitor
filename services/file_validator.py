
import logging
import stat
import time
from pathlib import Path

logger = logging.getLogger("folder_monitor")


class FileStabilityError(Exception):
    """Raised when a file cannot be verified as stable."""


def is_file_stable(
    file_path: str | Path,
    check_interval: float = 1.0,
    stable_checks: int = 3,
    timeout: float = 60.0,
) -> bool:
    """
    Check whether a file's size remains unchanged across
    consecutive checks.

    Temporary permission errors are retried until timeout.

    Args:
        file_path: Path to the file.
        check_interval: Seconds between checks.
        stable_checks: Number of consecutive unchanged observations.
        timeout: Maximum time to wait.

    Returns:
        True when the file is stable.

    Raises:
        ValueError: If configuration parameters are invalid.
        FileStabilityError: If the file cannot be verified.
    """

    path = Path(file_path)

    if check_interval <= 0:
        raise ValueError("check_interval must be greater than zero.")

    if stable_checks < 2:
        raise ValueError("stable_checks must be at least 2.")

    if timeout <= 0:
        raise ValueError("timeout must be greater than zero.")

    start_time = time.monotonic()
    deadline = start_time + timeout

    previous_size = None
    unchanged_checks = 0

    while True:
        remaining_time = deadline - time.monotonic()

        if remaining_time <= 0:
            raise FileStabilityError(
                f"File did not become stable within {timeout} seconds: {path}"
            )

        try:
            file_stat = path.stat()

        except FileNotFoundError as exc:
            raise FileStabilityError(
                f"File does not exist: {path}"
            ) from exc

        except PermissionError as exc:
            logger.warning(
                "Temporary permission error while checking %s: %s",
                path,
                exc,
            )

            previous_size = None
            unchanged_checks = 0

            time.sleep(min(check_interval, remaining_time))
            continue

        except OSError as exc:
            raise FileStabilityError(
                f"Unable to access file {path}: {exc}"
            ) from exc

        if not stat.S_ISREG(file_stat.st_mode):
            raise FileStabilityError(
                f"Path is not a regular file: {path}"
            )

        current_size = file_stat.st_size

        if current_size == previous_size:
            unchanged_checks += 1
        else:
            unchanged_checks = 1

        if unchanged_checks >= stable_checks:
            logger.info("File is stable: %s", path)
            return True

        previous_size = current_size

        remaining_time = deadline - time.monotonic()

        if remaining_time <= 0:
            raise FileStabilityError(
                f"File did not become stable within {timeout} seconds: {path}"
            )

        time.sleep(min(check_interval, remaining_time))
