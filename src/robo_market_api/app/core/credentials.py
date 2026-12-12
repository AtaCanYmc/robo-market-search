"""Request-local credential redaction, including logs emitted by provider SDKs."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
import logging
from typing import Any
from urllib.parse import quote, quote_plus

_secrets: ContextVar[tuple[str, ...]] = ContextVar("byok_secrets", default=())


def credential_values(value: Any) -> list[str]:
    """Collect string leaves only from explicitly credential-bearing values."""
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, Mapping):
        return [secret for item in value.values() for secret in credential_values(item)]
    if isinstance(value, (list, tuple)):
        return [secret for item in value for secret in credential_values(item)]
    return []


def redact(text: str) -> str:
    for secret in _secrets.get():
        text = text.replace(secret, "[REDACTED]")
    return text


@contextmanager
def credential_scope(values: list[str]) -> Iterator[None]:
    variants = {
        variant for value in values if value for variant in (value, value.strip(), quote(value, safe=""), quote_plus(value))
    }
    variants.discard("")
    token = _secrets.set(tuple(sorted(variants, key=len, reverse=True)))
    try:
        yield
    finally:
        _secrets.reset(token)


def install_log_redaction() -> None:
    previous = logging.getLogRecordFactory()
    if getattr(previous, "_byok_redaction", False):
        return

    def record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = previous(*args, **kwargs)
        if _secrets.get():
            record.msg = redact(record.getMessage())
            record.args = ()
            # A formatter could append an unredacted exception after getMessage().
            if record.exc_info:
                record.msg += " [provider exception details withheld]"
                record.exc_info = None
            record.exc_text = None
            record.stack_info = None
        return record

    record_factory._byok_redaction = True  # type: ignore[attr-defined]
    logging.setLogRecordFactory(record_factory)
