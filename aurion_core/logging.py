"""Small logging helper kept compatible with existing engine modules."""

from __future__ import annotations

import logging


_logger = logging.getLogger("aurion-core")


def log(message: str) -> None:
    """Log a single line through the shared Aurion logger."""
    _logger.info(message)
