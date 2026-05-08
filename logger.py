import logging
from logging.handlers import RotatingFileHandler

from platform_utils import get_config_dir


_LOGGER = None
_EVENT_LOG = []
_EVENT_CAP = 500


def get_logger():
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER

    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)
    log_path = config_dir / "filesorter.log"

    logger = logging.getLogger("filesorter")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(log_path, maxBytes=1_048_576, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.handlers.clear()
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    _LOGGER = logger
    return logger


def add_event(timestamp, action, src="", dest="", reason=""):
    entry = {
        "timestamp": timestamp,
        "action": action,
        "src": src,
        "dest": dest,
        "reason": reason,
    }
    _EVENT_LOG.append(entry)
    if len(_EVENT_LOG) > _EVENT_CAP:
        del _EVENT_LOG[0 : len(_EVENT_LOG) - _EVENT_CAP]


def get_event_log():
    return list(_EVENT_LOG)


def clear_event_log():
    _EVENT_LOG.clear()
