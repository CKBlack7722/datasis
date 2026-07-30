from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

APP_NAME = "Datasis"
APP_VERSION = "0.9.0"
CLI_SCHEMA_VERSION = "1.0"


def user_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / "AppData" / "Local" / APP_NAME


def default_user_folder() -> Path:
    documents = Path.home() / "Documents"
    return documents if documents.is_dir() else Path.home()


def configure_logging() -> Path:
    log_dir = user_data_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "datasis.log"

    root_logger = logging.getLogger()
    for existing_handler in root_logger.handlers[:]:
        if not getattr(existing_handler, "_datasis_handler", False):
            continue
        if getattr(existing_handler, "baseFilename", None) == str(log_path):
            return log_path
        root_logger.removeHandler(existing_handler)
        existing_handler.close()

    handler = RotatingFileHandler(
        log_path,
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handler._datasis_handler = True
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)
    return log_path


def shutdown_logging() -> None:
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        if getattr(handler, "_datasis_handler", False):
            root_logger.removeHandler(handler)
            handler.close()
