"""Small logging helper so every service logs in a consistent format.

Usage::

    from src.utils.logger import get_logger

    logger = get_logger(__name__)
    logger.info("Loaded %d rows", len(df))

Prefer this over ``print()`` in services: log levels let you silence or
amplify output via the ``LOG_LEVEL`` env var without editing code.
"""

from __future__ import annotations

import logging

from src.config import settings

# basicConfig only takes effect on its first call; this flag makes sure we
# configure the root logger exactly once, no matter how many modules import us.
_CONFIGURED = False


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger, configuring root handlers on first use."""
    global _CONFIGURED
    if not _CONFIGURED:
        logging.basicConfig(
            level=settings.LOG_LEVEL,
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )
        _CONFIGURED = True
    return logging.getLogger(name)
