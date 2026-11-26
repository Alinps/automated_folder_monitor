
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOGGER_NAME = "folder_monitor"
LOG_FILE_NAME = "application.log"


def setup_logger(
    log_directory: str | Path = "logs",
    log_level: int = logging.INFO,
) -> logging.Logger:
    """
    Configure the application logger.

    Args:
        log_directory: Directory where log files are stored.
        log_level: Minimum logging level.

    Returns:
        logging.Logger: Configured application logger.
    """

    log_path = Path(log_directory)
    log_path.mkdir(parents=True, exist_ok=True)

    log_file = (log_path / LOG_FILE_NAME).resolve()

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(log_level)
    logger.propagate = False

    # Check whether the existing handlers belong to the
    # requested log directory.
    file_handlers = [
        handler
        for handler in logger.handlers
        if isinstance(handler, RotatingFileHandler)
        and Path(handler.baseFilename).resolve() == log_file
    ]

    console_handlers = [
        handler
        for handler in logger.handlers
        if isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, logging.FileHandler)
    ]

    # Reuse handlers when they are already correctly configured.
    if (
        len(file_handlers) == 1
        and len(console_handlers) == 1
        and len(logger.handlers) == 2
    ):
        for handler in logger.handlers:
            handler.setLevel(log_level)

        return logger

    # Remove and close old handlers before reconfiguration.
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler.
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )

    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    # Console handler.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
