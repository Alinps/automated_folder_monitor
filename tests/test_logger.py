
import logging

from utils.logger import setup_logger


def test_logger_creation(tmp_path):

    log_directory = tmp_path / "logs"

    logger = setup_logger(log_directory)

    assert isinstance(logger, logging.Logger)

    assert log_directory.exists()

    assert (log_directory / "application.log").exists()


def test_logger_handlers():

    logger = setup_logger("logs")

    assert len(logger.handlers) >= 2


def test_logger_writes_message(tmp_path):

    log_directory = tmp_path / "logs"

    logger = setup_logger(log_directory)

    logger.info("Test logging message")

    for handler in logger.handlers:
        handler.flush()

    log_file = log_directory / "application.log"

    content = log_file.read_text(encoding="utf-8")

    assert "Test logging message" in content


def test_logger_does_not_duplicate_handlers(tmp_path):

    log_directory = tmp_path / "logs"

    logger1 = setup_logger(log_directory)
    logger2 = setup_logger(log_directory)

    assert logger1 is logger2

    assert len(logger1.handlers) == len(logger2.handlers)
