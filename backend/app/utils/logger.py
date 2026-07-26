import logging
from app.core.config import get_settings


def setup_logging() -> None:
    """
    Configures the root logger once at application startup.
    All child loggers (logging.getLogger(__name__)) inherit this configuration.

    Note: logging.basicConfig() is idempotent — it only adds handlers if none exist.
    We explicitly set the root level separately so it always takes effect.
    """
    settings = get_settings()
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    # Explicitly set the level — basicConfig skips this if handlers already exist
    logging.root.setLevel(log_level)
