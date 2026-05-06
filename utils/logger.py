"""Logging configuration for the application."""

import logging
import sys
from utils.constants import LOG_LEVEL, LOG_FORMAT

# Create logger
logger = logging.getLogger("yt_summarizer")
logger.setLevel(LOG_LEVEL)

# Console handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(LOG_LEVEL)

# Formatter
formatter = logging.Formatter(LOG_FORMAT)
console_handler.setFormatter(formatter)

# Add handler to logger
logger.addHandler(console_handler)

# Suppress third-party loggers
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("streamlit").setLevel(logging.WARNING)


def get_logger(name):
    """Get a logger instance."""
    return logging.getLogger(f"yt_summarizer.{name}")
