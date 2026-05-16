"""
Structured logging for IC-Pilot.

Provides JSON-formatted logging with stage tracking for
EDA flow progress monitoring.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class PilotLogger:
    """Structured JSON logger for EDA flow tracking.

    Wraps Python's logging module with automatic JSON formatting
    and stage-aware context.

    Usage:
        logger = PilotLogger("ic_pilot.eda")
        logger.info("Starting synthesis", stage="synthesis", module="top")
        # Output: {"ts": "...", "level": "INFO", "logger": "ic_pilot.eda",
        #           "msg": "Starting synthesis", "stage": "synthesis", ...}
    """

    def __init__(
        self,
        name: str,
        level: str = "INFO",
        log_file: Optional[Path] = None,
    ):
        """Initialize structured logger.

        Args:
            name: Logger name (typically __name__).
            level: Log level string (DEBUG/INFO/WARNING/ERROR).
            log_file: Optional file path for persistent log output.
        """
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        self._logger.handlers.clear()

        # Console handler with JSON format
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(JsonFormatter())
        self._logger.addHandler(console)

        # File handler if specified
        if log_file:
            log_file = Path(log_file)
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(str(log_file), encoding="utf-8")
            file_handler.setFormatter(JsonFormatter())
            self._logger.addHandler(file_handler)

    def debug(self, msg: str, **extra):
        self._logger.debug(msg, extra={"extra_fields": extra})

    def info(self, msg: str, **extra):
        self._logger.info(msg, extra={"extra_fields": extra})

    def warning(self, msg: str, **extra):
        self._logger.warning(msg, extra={"extra_fields": extra})

    def error(self, msg: str, **extra):
        self._logger.error(msg, extra={"extra_fields": extra})


class JsonFormatter(logging.Formatter):
    """Custom formatter that outputs log records as JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        extra = getattr(record, "extra_fields", {})
        log_entry.update(extra)
        return json.dumps(log_entry, ensure_ascii=False)


def get_logger(name: str, log_file: Optional[str] = None) -> PilotLogger:
    """Factory function for creating a PilotLogger.

    Args:
        name: Logger name.
        log_file: Optional log file path.

    Returns:
        Configured PilotLogger instance.
    """
    return PilotLogger(name, log_file=Path(log_file) if log_file else None)
