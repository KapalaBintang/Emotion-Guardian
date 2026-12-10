import json
import logging
from datetime import datetime, timezone

from app.core.config import get_settings


class _JsonFormatter(logging.Formatter):
    """Outputs single-line JSON log records for structured log ingestion."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging() -> None:
    """
    Configures the root logger once at application startup.
    Supports plain text (LOG_FORMAT=text) and JSON lines (LOG_FORMAT=json).
    """
    settings = get_settings()
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    log_format = getattr(settings, "log_format", "text")

    handler = logging.StreamHandler()
    if log_format == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )

    logging.basicConfig(
        level=log_level,
        handlers=[handler],
        force=False,
    )
    if log_format == "json" and logging.root.handlers:
        for h in logging.root.handlers:
            h.setFormatter(_JsonFormatter())

    # Explicitly set the level — basicConfig skips this if handlers already exist
    logging.root.setLevel(log_level)
