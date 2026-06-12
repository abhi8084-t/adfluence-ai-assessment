"""
common/logger.py
Centralized structured logger for all modules.
"""
import logging
import sys
from functools import lru_cache


def _build_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(fmt)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


@lru_cache(maxsize=None)
def get_logger(name: str) -> logging.Logger:
    """Return a cached logger instance for the given module name."""
    return _build_logger(name)