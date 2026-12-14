"""Structured logging configuration: console + daily-rotated log file."""

from __future__ import annotations

import logging
import os
from logging.handlers import TimedRotatingFileHandler

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def setup_logging(level: str = "INFO") -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]

    log_dir = os.environ.get("LOG_DIR", "logs")
    retention = int(os.environ.get("LOG_RETENTION_DAYS", "7"))
    if log_dir and retention > 0:
        os.makedirs(log_dir, exist_ok=True)
        handlers.append(
            TimedRotatingFileHandler(
                os.path.join(log_dir, "mirror.log"),
                when="midnight",
                backupCount=retention,
                encoding="utf-8",
            )
        )

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=_FORMAT,
        handlers=handlers,
    )
