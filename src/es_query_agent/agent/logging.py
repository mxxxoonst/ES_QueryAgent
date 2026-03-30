"""Structured logging helpers for agent runtime."""

from __future__ import annotations

import logging
from typing import Any


def get_agent_logger() -> logging.Logger:
    """Return shared logger for agent runtime modules."""
    logger = logging.getLogger("es_query_agent.agent")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def log_event(logger: logging.Logger, event: str, **kwargs: Any) -> None:
    """Log compact structured-like events without external deps."""
    details = " ".join(f"{key}={value}" for key, value in sorted(kwargs.items()))
    logger.info("event=%s %s", event, details)
