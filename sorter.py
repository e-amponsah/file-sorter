import calendar
import os
import shutil
import time
from pathlib import Path

from duplicates import handle_duplicate
from metadata import get_music_subfolder, get_photo_subfolder
from rules_engine import evaluate_rules


SKIP_EXTENSIONS = {".part", ".crdownload", ".tmp"}
MAX_MOVE_RETRIES = 8
RETRY_DELAY_SECONDS = 0.4


def resolve_destination(file_path: str, rule: dict, _config: dict):
    dest = str(rule.get("dest", "")).strip()
    if not dest:
        return None

    if bool(rule.get("date_subfolders", False)):
        mtime = os.path.getmtime(file_path)
        local_time = time.localtime(mtime)
        year = str(local_time.tm_year)
        month = calendar.month_abbr[local_time.tm_mon] or str(local_time.tm_mon)
        dest = os.path.join(dest, year, month)

    os.makedirs(dest, exist_ok=True)
    return dest


def _is_file_ready(file_path: str) -> bool:
    try:
        size_a = os.path.getsize(file_path)
        with open(file_path, "ab"):
            pass
        time.sleep(0.1)
        size_b = os.path.getsize(file_path)
        return size_a == size_b
    except OSError:
        return False


def _move_with_retry(src_path: str, final_dest_path: str):
    last_error = None
    for attempt in range(1, MAX_MOVE_RETRIES + 1):
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Source file not found: {src_path}")
        try:
            if not _is_file_ready(src_path):
                raise PermissionError(f"File still in use: {Path(src_path).name}")
            shutil.move(src_path, final_dest_path)
            return
        except (PermissionError, OSError, shutil.Error) as exc:
            last_error = exc
            if attempt < MAX_MOVE_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
                continue
            break
    raise TimeoutError(
        f"Could not move '{Path(src_path).name}' after {MAX_MOVE_RETRIES} retries. "
        f"Last error: {last_error}"
    )


def move_file(file_path: str, config: dict):
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return None

    ext = path.suffix.lower()
    if not ext or ext in SKIP_EXTENSIONS:
        return None

    rule = evaluate_rules(file_path, config)
    if not rule:
        return None

    base_dest = resolve_destination(file_path, rule, config)
    if not base_dest:
        return {"action": "error", "message": f"No destination configured for rule: {path.name}", "src": file_path}

    final_dir = base_dest
    if bool(rule.get("metadata_sorting", False)):
        photo_subfolder = get_photo_subfolder(file_path)
        if photo_subfolder:
            final_dir = os.path.join(final_dir, photo_subfolder)
        else:
            music_subfolder = get_music_subfolder(file_path)
            if music_subfolder:
                final_dir = os.path.join(final_dir, music_subfolder)
        os.makedirs(final_dir, exist_ok=True)

    desired_dest = os.path.join(final_dir, path.name)
    action = str(rule.get("on_duplicate", "rename")).strip().lower()
    final_dest = handle_duplicate(file_path, desired_dest, action)
    if final_dest is None:
        return {
            "action": "skipped",
            "message": f"Skipped duplicate: {path.name}",
            "src": file_path,
            "dest_path": desired_dest,
            "reason": "duplicate",
        }

    if action == "overwrite" and os.path.exists(final_dest):
        os.remove(final_dest)

    _move_with_retry(file_path, final_dest)
    return {
        "action": "moved",
        "message": f"Moved {path.name} -> {final_dest}",
        "src": file_path,
        "dest_path": final_dest,
        "reason": "",
    }
