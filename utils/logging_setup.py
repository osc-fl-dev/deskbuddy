"""
utils/logging_setup.py
Logs rotativos en ~/.deskbuddy.log para diagnosticar la app empaquetada.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_PATH = os.path.expanduser("~/.deskbuddy.log")
_MAX_BYTES = 512 * 1024
_BACKUPS = 2


def setup_logging(level: int = logging.INFO) -> str:
    root = logging.getLogger()
    for handler in root.handlers:
        if isinstance(handler, RotatingFileHandler):
            return LOG_PATH

    root.setLevel(level)
    handler = RotatingFileHandler(
        LOG_PATH, maxBytes=_MAX_BYTES, backupCount=_BACKUPS, encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    root.addHandler(handler)
    return LOG_PATH
