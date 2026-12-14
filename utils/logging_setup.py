"""Logging configuration: console + two daily-rotated log files.

- ``mirror.log``  (LOG_RETENTION_DAYS, default 7): INFO and above — how the
  project is performing, plus warnings and errors. Transient retry/flood-wait
  chatter from ``utils.retry`` is excluded so it doesn't drown real signal.
- ``debug.log``   (DEBUG_LOG_RETENTION_DAYS, default 4): DEBUG records from
  this project plus everything from ``utils.retry`` (flood waits, backoffs).
- Console: everything at LOG_LEVEL and above (unchanged behaviour).
"""

from __future__ import annotations

import logging
import os
from logging.handlers import TimedRotatingFileHandler

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
_RETRY_LOGGER = "utils.retry"


class _MainFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return record.name != _RETRY_LOGGER


class _DebugFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.name == _RETRY_LOGGER:
            return True
        return record.levelno == logging.DEBUG


def _file_handler(path: str, days: int, level: int, flt: logging.Filter):
    h = TimedRotatingFileHandler(
        path, when="midnight", backupCount=days, encoding="utf-8"
    )
    h.setLevel(level)
    h.addFilter(flt)
    return h


def setup_logging(level: str = "INFO") -> None:
    console = logging.StreamHandler()
    console.setLevel(getattr(logging, level.upper(), logging.INFO))
    handlers: list[logging.Handler] = [console]

    log_dir = os.environ.get("LOG_DIR", "logs")
    main_days = int(os.environ.get("LOG_RETENTION_DAYS", "7"))
    debug_days = int(os.environ.get("DEBUG_LOG_RETENTION_DAYS", "4"))
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        if main_days > 0:
            handlers.append(_file_handler(
                os.path.join(log_dir, "mirror.log"), main_days,
                logging.INFO, _MainFilter()))
        if debug_days > 0:
            handlers.append(_file_handler(
                os.path.join(log_dir, "debug.log"), debug_days,
                logging.DEBUG, _DebugFilter()))

    # Root passes everything; each handler applies its own level/filter.
    logging.basicConfig(level=logging.DEBUG, format=_FORMAT, handlers=handlers)
    # Keep library internals out of debug output.
    logging.getLogger("telethon").setLevel(logging.INFO)
    logging.getLogger("asyncio").setLevel(logging.INFO)
