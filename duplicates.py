import os
from pathlib import Path


def _build_renamed_path(dest_path: str, index: int) -> str:
    path = Path(dest_path)
    return str(path.with_name(f"{path.stem} ({index}){path.suffix}"))


def handle_duplicate(src_path: str, dest_path: str, action: str):
    """
    Resolve duplicate destination conflicts.

    Returns:
    - str path to use for final destination
    - None when duplicate should be skipped
    """
    if not os.path.exists(dest_path):
        return dest_path

    src_size = os.path.getsize(src_path)
    dest_size = os.path.getsize(dest_path)
    sizes_match = src_size == dest_size

    normalized_action = (action or "rename").strip().lower()

    if normalized_action == "skip" and sizes_match:
        return None

    if normalized_action == "rename":
        index = 1
        candidate = _build_renamed_path(dest_path, index)
        while os.path.exists(candidate):
            index += 1
            candidate = _build_renamed_path(dest_path, index)
        return candidate

    # Overwrite, or unknown action fallback.
    return dest_path
