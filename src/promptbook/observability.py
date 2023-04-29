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

import sentry_sdk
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


def get_logger(name: str = "promptbook") -> Any:
    configure_logging()
    return structlog.get_logger(name)


def init_error_tracking(dsn: str | None = None) -> bool:
    """Initialise Sentry when a DSN is configured.

    Returns True when error tracking is active. An empty or
    missing DSN disables it silently by design: Promptbook is
    local-first and must run fully offline.
    """
    chosen = dsn if dsn is not None else os.environ.get("SENTRY_DSN", "")
    if not chosen.strip():
        return False
    sentry_sdk.init(dsn=chosen.strip(), traces_sample_rate=0.0)
    return True


def record_command(command: str, outcome: str) -> None:
    COMMANDS.labels(command=command or "unknown", outcome=outcome).inc()


def record_mutation(entity: str) -> None:
    MUTATIONS.labels(entity=entity).inc()


def metrics_text() -> str:
    return generate_latest(REGISTRY).decode("utf-8")
