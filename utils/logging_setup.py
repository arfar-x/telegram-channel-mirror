"""Logging configuration: console + two daily-rotated log files.

- ``mirror-YYYY-MM-DD.log``  (LOG_RETENTION_DAYS, default 7): INFO and above — how the
  project is performing, plus warnings and errors. Transient retry/flood-wait
  chatter from ``utils.retry`` is excluded so it doesn't drown real signal.
- ``debug-YYYY-MM-DD.log``   (DEBUG_LOG_RETENTION_DAYS, default 4): DEBUG records from
  this project plus everything from ``utils.retry`` (flood waits, backoffs).
- Console: everything at LOG_LEVEL and above (unchanged behaviour).
"""

from __future__ import annotations

import datetime
import logging
import os
import re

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


class DatedFileHandler(logging.FileHandler):
    """Writes to ``<prefix>-YYYY-MM-DD.log``, switching files at midnight and
    deleting files of this prefix older than ``days`` days."""

    def __init__(self, directory: str, prefix: str, days: int):
        self._dir, self._prefix, self._days = directory, prefix, days
        self._date = datetime.date.today()
        super().__init__(self._path(self._date), encoding="utf-8")
        self._prune()

    def _path(self, d: datetime.date) -> str:
        return os.path.join(self._dir, f"{self._prefix}-{d.isoformat()}.log")

    def _prune(self) -> None:
        cutoff = datetime.date.today() - datetime.timedelta(days=self._days - 1)
        for name in os.listdir(self._dir):
            m = re.fullmatch(rf"{re.escape(self._prefix)}-(\d{{4}}-\d{{2}}-\d{{2}})\.log", name)
            if m and datetime.date.fromisoformat(m.group(1)) < cutoff:
                try:
                    os.remove(os.path.join(self._dir, name))
                except OSError:
                    pass

    def emit(self, record: logging.LogRecord) -> None:
        today = datetime.date.today()
        if today != self._date:
            self.acquire()
            try:
                self.close()
                self._date = today
                self.baseFilename = os.path.abspath(self._path(today))
                self._prune()
            finally:
                self.release()
        super().emit(record)  # reopens the stream lazily after close()


def _file_handler(directory: str, prefix: str, days: int, level: int, flt: logging.Filter):
    h = DatedFileHandler(directory, prefix, days)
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
                log_dir, "mirror", main_days,
                logging.INFO, _MainFilter()))
        if debug_days > 0:
            handlers.append(_file_handler(
                log_dir, "debug", debug_days,
                logging.DEBUG, _DebugFilter()))

    # Root passes everything; each handler applies its own level/filter.
    logging.basicConfig(level=logging.DEBUG, format=_FORMAT, handlers=handlers)
    # Keep library internals out of debug output.
    logging.getLogger("telethon").setLevel(logging.INFO)
    logging.getLogger("asyncio").setLevel(logging.INFO)
