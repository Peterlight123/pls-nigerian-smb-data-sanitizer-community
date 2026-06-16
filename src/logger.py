"""
logger.py
---------
Centralised logging configuration for the PLS Nigerian SMB Data Sanitizer.
Provides both console and file handlers with structured, timestamped output.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def get_logger(
    name: str,
    log_level: str = "INFO",
    log_dir: Optional[Path] = None,
) -> logging.Logger:
    """
    Build and return a named logger with console and optional file handlers.

    Parameters
    ----------
    name:
        Logger name (typically the calling module's ``__name__``).
    log_level:
        One of DEBUG, INFO, WARNING, ERROR, CRITICAL.
    log_dir:
        Directory in which to write the rotating log file.  When *None* the
        file handler is omitted.

    Returns
    -------
    logging.Logger
        Fully configured logger instance.
    """
    logger = logging.getLogger(name)

    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    if log_dir is not None:
        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"pipeline_{timestamp}.log"

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.propagate = False
    return logger
