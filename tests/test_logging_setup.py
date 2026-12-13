"""Tests del log rotativo."""

import logging
from logging.handlers import RotatingFileHandler

import pytest

import utils.logging_setup as logging_setup


@pytest.fixture(autouse=True)
def _restore_root_logger():
    root = logging.getLogger()
    old_level = root.level
    old_handlers = list(root.handlers)
    yield
    for handler in list(root.handlers):
        if handler not in old_handlers:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(old_level)


def test_setup_logging_creates_file(tmp_path, monkeypatch):
    path = tmp_path / "deskbuddy.log"
    monkeypatch.setattr(logging_setup, "LOG_PATH", str(path))

    assert logging_setup.setup_logging(logging.DEBUG) == str(path)

    handlers = [
        handler
        for handler in logging.getLogger().handlers
        if isinstance(handler, RotatingFileHandler)
    ]
    assert len(handlers) == 1
    logging.getLogger("test").info("hola")
    handlers[0].flush()
    assert path.exists()
    assert "hola" in path.read_text(encoding="utf-8")


def test_setup_logging_is_idempotent(tmp_path, monkeypatch):
    path = tmp_path / "deskbuddy.log"
    monkeypatch.setattr(logging_setup, "LOG_PATH", str(path))

    logging_setup.setup_logging()
    logging_setup.setup_logging()

    handlers = [
        handler
        for handler in logging.getLogger().handlers
        if isinstance(handler, RotatingFileHandler)
    ]
    assert len(handlers) == 1
