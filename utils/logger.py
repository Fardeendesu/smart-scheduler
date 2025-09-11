# utils/logger.py
# ----------------------------------
"""
Logger utility for the project.
Provides a standardized, production-ready logging setup for all modules.
Supports console and file logging with rotation for heavy workloads.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime

# -----------------------------
# Configuration
# -----------------------------
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# Rotating log file: max 10MB per file, keep 5 backups
LOG_FILE = os.path.join(LOG_DIR, "project.log")
MAX_LOG_SIZE = 10 * 1024 * 1024  # 10 MB
BACKUP_COUNT = 5

# -----------------------------
# Logger Setup
# -----------------------------
def get_logger(name: str = "project_logger",
               console_level=logging.INFO,
               file_level=logging.DEBUG) -> logging.Logger:
    """
    Returns a configured logger instance.
    
    Args:
        name (str): Logger name (typically __name__)
        console_level (int): Logging level for console output
        file_level (int): Logging level for file output

    Returns:
        logging.Logger: Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)  # capture all levels

    if not logger.hasHandlers():
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(console_level)
        console_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # Rotating file handler
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=MAX_LOG_SIZE, backupCount=BACKUP_COUNT, encoding="utf-8"
        )
        file_handler.setLevel(file_level)
        file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger
