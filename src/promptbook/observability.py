"""Structured logging, error tracking, and metrics.

Logging is structured (structlog) and goes to stderr so CLI
JSON on stdout stays machine-readable. Error tracking is
opt-in through the SENTRY_DSN environment variable and is
never required to run Promptbook. Metrics are Prometheus
counters rendered on demand by the ``metrics`` command.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

import structlog
from prometheus_client import CollectorRegistry, Counter, generate_latest

REGISTRY = CollectorRegistry()
COMMANDS = Counter(
    "promptbook_commands_total",
    "CLI commands executed, by command and outcome",
    ["command", "outcome"],
    registry=REGISTRY,
)
MUTATIONS = Counter(
    "promptbook_mutations_total",
    "Audited mutations, by entity",
    ["entity"],
    registry=REGISTRY,
)

_configured = False


def configure_logging(level: str | None = None) -> None:
    """Configure structlog once, honouring PROMPTBOOK_LOG_LEVEL."""
    global _configured
    if _configured:
        return
    chosen = (level or os.environ.get("PROMPTBOOK_LOG_LEVEL", "INFO")).upper()
    numeric = getattr(logging, chosen, None)
    if not isinstance(numeric, int):
        raise ValueError(f"unknown log level {chosen}")
    logging.basicConfig(level=numeric, stream=sys.stderr, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(numeric),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    _configured = True
