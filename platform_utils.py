import os
import platform
from pathlib import Path


def get_default_sources():
    system_name = platform.system()
    home = Path.home()

    if system_name == "Windows":
        appdata_str = os.environ.get("APPDATA", "")
        candidates = [home / "Downloads"]
        if appdata_str:
            candidates.append(Path(appdata_str) / "Telegram Desktop" / "Downloads")
    elif system_name == "Darwin":
        candidates = [
            home / "Downloads",
            home / "Library" / "Application Support" / "Telegram Desktop" / "Downloads",
        ]
    else:
        candidates = [
            home / "Downloads",
            home / ".local" / "share" / "TelegramDesktop" / "downloads",
        ]

    existing = []
    for path in candidates:
        if path.exists():
            existing.append(path)
    return existing


def get_config_dir():
    system_name = platform.system()
    home = Path.home()

    if system_name == "Windows":
        appdata = Path(os.environ["APPDATA"])
        return appdata / "filesorter"
    if system_name == "Darwin":
        return home / "Library" / "Application Support" / "filesorter"

    xdg_home = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg_home) if xdg_home else home / ".config"
    return base / "filesorter"
