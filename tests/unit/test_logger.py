"""
Unit tests for setup_logging() and the logger utility.

Patching note: logger.py does `from app.core.config import get_settings`, so we must
patch `app.utils.logger.get_settings` (the local binding), not `app.core.config.get_settings`.
"""
import logging


def test_setup_logging_sets_root_level(mocker):
    """setup_logging() must set the root logger to the level from Settings."""
    mocker.patch("app.utils.logger.get_settings", return_value=mocker.MagicMock(log_level="WARNING"))

    from app.utils.logger import setup_logging
    setup_logging()

    assert logging.root.level == logging.WARNING


def test_setup_logging_default_info_level(mocker):
    """Default log level in Settings is INFO."""
    mocker.patch("app.utils.logger.get_settings", return_value=mocker.MagicMock(log_level="INFO"))

    from app.utils.logger import setup_logging
    setup_logging()

    assert logging.root.level == logging.INFO


def test_setup_logging_debug_level(mocker):
    """DEBUG level must be set correctly on the root logger."""
    mocker.patch("app.utils.logger.get_settings", return_value=mocker.MagicMock(log_level="DEBUG"))

    from app.utils.logger import setup_logging
    setup_logging()

    assert logging.root.level == logging.DEBUG


def test_setup_logging_invalid_level_falls_back_to_info(mocker):
    """An unrecognised log level string must not crash — falls back to INFO."""
    mocker.patch("app.utils.logger.get_settings", return_value=mocker.MagicMock(log_level="NONSENSE"))

    from app.utils.logger import setup_logging
    # Should not raise
    setup_logging()

    # getattr(logging, "NONSENSE", logging.INFO) → INFO
    assert logging.root.level == logging.INFO


def test_child_loggers_inherit_root_level(mocker):
    """Child loggers must report the root-configured level when they have no level set."""
    mocker.patch("app.utils.logger.get_settings", return_value=mocker.MagicMock(log_level="DEBUG"))

    from app.utils.logger import setup_logging
    setup_logging()

    # Use a unique name to avoid any pre-existing level set by other tests
    child = logging.getLogger("app.utils.logger.test_unique_child")
    child.setLevel(logging.NOTSET)  # Ensure child inherits from root
    assert child.isEnabledFor(logging.DEBUG)
