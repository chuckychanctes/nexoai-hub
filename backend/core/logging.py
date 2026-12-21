import logging
import re
from logging.handlers import RotatingFileHandler

from backend.core.config import BASE_DIR, settings

_SENSITIVE_PATTERNS = (
    (
        re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
    (
        re.compile(r"\bnxh_[0-9a-fA-F]{16}_[A-Za-z0-9_-]+"),
        "nxh_[REDACTED]",
    ),
    (
        re.compile(
            r"((?:password|secret|token|api_key|jwt_secret_key)\s*[=:]\s*)([^\s,;'\"]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
)


class SensitiveDataFilter(logging.Filter):
    """Redacta secretos, tokens y credenciales antes de escribir en logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        scrubbed = message

        for pattern, replacement in _SENSITIVE_PATTERNS:
            scrubbed = pattern.sub(replacement, scrubbed)

        if scrubbed != message:
            record.msg = scrubbed
            record.args = ()

        return True


def configure_logging():
    log_dir = BASE_DIR / "logs"
    log_dir.mkdir(exist_ok=True)

    logger = logging.getLogger("nexoai")

    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))

    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    sensitive_filter = SensitiveDataFilter()

    file_handler = RotatingFileHandler(
        log_dir / "nexoai.log",
        maxBytes=5_000_000,
        backupCount=3,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)
    file_handler.addFilter(sensitive_filter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(sensitive_filter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = configure_logging()
