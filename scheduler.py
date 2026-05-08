import os
import threading
import time


SECONDS_IN_DAY = 86400


def run_cleanup(config: dict, log_func=print):
    cleanup_days = min(365, max(1, int(config.get("cleanup_days", 30) or 30)))
    threshold = cleanup_days * SECONDS_IN_DAY
    recursive = bool(config.get("cleanup_recursive", False))
    removed = 0

    for folder in config.get("cleanup_folders", []):
        folder = str(folder).strip()
        if not folder or not os.path.isdir(folder):
            continue

        if recursive:
            for root, _dirs, files in os.walk(folder):
                for filename in files:
                    removed += _delete_if_stale(os.path.join(root, filename), threshold, log_func)
        else:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.is_file(follow_symlinks=False):
                        removed += _delete_if_stale(entry.path, threshold, log_func)

    log_func(f"Cleanup complete: {removed} files removed.")
    return removed


def _delete_if_stale(file_path: str, threshold: int, log_func):
    try:
        if time.time() - os.path.getatime(file_path) <= threshold:
            return 0
        log_func(f"Removing stale file: {file_path}")
        os.remove(file_path)
        return 1
    except PermissionError:
        log_func(f"Permission denied during cleanup: {file_path}")
    except OSError as exc:
        log_func(f"Cleanup error for {file_path}: {exc}")
    return 0


class CleanupScheduler:
    def __init__(self, config_provider, log_func=print):
        self._config_provider = config_provider
        self._log = log_func
        self._timer = None
        self._stopped = False

    def start(self):
        self._stopped = False
        self._schedule(0)

    def stop(self):
        self._stopped = True
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _schedule(self, delay):
        if self._stopped:
            return
        self._timer = threading.Timer(delay, self._run_cycle)
        self._timer.daemon = True
        self._timer.start()

    def _run_cycle(self):
        if self._stopped:
            return
        config = self._config_provider() or {}
        if bool(config.get("cleanup_enabled", False)):
            run_cleanup(config, self._log)
        self._schedule(SECONDS_IN_DAY)
