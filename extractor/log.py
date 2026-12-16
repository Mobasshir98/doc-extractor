import json
import logging
import sys

_logger = logging.getLogger("extractor")
if not _logger.handlers:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    _logger.addHandler(handler)
    _logger.setLevel(logging.INFO)
    _logger.propagate = False


def _line(message, data):
    if not data:
        return message
    return f"{message} {json.dumps(data, default=str)}"


def log_info(message, data=None):
    _logger.info(_line(message, data))


def log_warning(message, data=None):
    _logger.warning(_line(message, data))


def log_error(message, error=None, data=None):
    data = dict(data or {})
    if error is not None:
        data["error"] = f"{type(error).__name__}: {error}"
    _logger.error(_line(message, data))
