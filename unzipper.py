import os
import shutil
import zipfile
from pathlib import Path


MAX_EXTRACT_FILE_SIZE = 500 * 1024 * 1024


def _archive_original(file_path: str, config: dict):
    archive_dest = str(config.get("archive_dest", "")).strip()
    if not archive_dest:
        return
    Path(archive_dest).mkdir(parents=True, exist_ok=True)
    target = Path(archive_dest) / Path(file_path).name
    if target.exists():
        index = 1
        while target.exists():
            target = target.with_name(f"{target.stem} ({index}){target.suffix}")
            index += 1
    shutil.move(file_path, str(target))


def handle_archive(file_path: str, config: dict):
    ext = Path(file_path).suffix.lower()
    if ext not in {".zip", ".rar"}:
        return None
    if not Path(file_path).exists():
        return None

    extract_dir = Path(file_path).parent / Path(file_path).stem
    extract_dir.mkdir(parents=True, exist_ok=True)

    if ext == ".zip":
        with zipfile.ZipFile(file_path, "r") as archive:
            for member in archive.infolist():
                if member.file_size > MAX_EXTRACT_FILE_SIZE:
                    return f"Skipped extraction (possible zip bomb): {Path(file_path).name}"
            archive.extractall(extract_dir)
        _archive_original(file_path, config)
        return f"Extracted archive to {extract_dir}"

    try:
        import rarfile
    except ImportError:
        return "RAR extraction skipped: install 'rarfile' dependency."

    with rarfile.RarFile(file_path, "r") as archive:
        for member in archive.infolist():
            if member.file_size > MAX_EXTRACT_FILE_SIZE:
                return f"Skipped extraction (possible zip bomb): {Path(file_path).name}"
        archive.extractall(extract_dir)
    _archive_original(file_path, config)
    return f"Extracted archive to {extract_dir}"
