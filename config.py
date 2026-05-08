import json
from pathlib import Path

from platform_utils import get_config_dir, get_default_sources

CONFIG_DIR = get_config_dir()
CONFIG_PATH = CONFIG_DIR / "config.json"


def _build_default_config() -> dict:
    home = Path.home()
    default_source_paths = get_default_sources()
    downloads = default_source_paths[0] if default_source_paths else (home / "Downloads")
    sorted_root = home / "Sorted Files"
    default_sources = [str(path) for path in default_source_paths]

    rule_groups = {
        "Documents": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv"],
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"],
        "Videos": [".mp4", ".mov", ".mkv", ".avi", ".wmv", ".webm"],
        "Audio": [".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg"],
        "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
        "Code": [".py", ".js", ".ts", ".json", ".html", ".css", ".md"],
    }

    default_rules = []
    for category, extensions in rule_groups.items():
        destination = str(sorted_root / category)
        for ext in extensions:
            default_rules.append(
                {
                    "ext": ext,
                    "dest": destination,
                    "date_subfolders": False,
                    "on_duplicate": "rename",
                }
            )

    return {
        "sources": default_sources,
        "rules": default_rules,
        "run_at_startup": False,
        "auto_unzip": False,
        "archive_dest": str(sorted_root / "Archived Originals"),
        "cleanup_enabled": False,
        "cleanup_folders": [str(downloads)] if downloads.exists() else [],
        "cleanup_days": 30,
        "cleanup_recursive": False,
        "disabled_default_sources": [],
        "disabled_default_rules": [],
    }


DEFAULT_CONFIG = _build_default_config()


def _rule_signature(rule: dict) -> str:
    return (
        f"{rule.get('ext', '').strip().lower()}|"
        f"{rule.get('pattern', '').strip()}|"
        f"{rule.get('dest', '').strip()}|"
        f"{bool(rule.get('date_subfolders', False))}|"
        f"{rule.get('on_duplicate', 'rename').strip().lower()}|"
        f"{bool(rule.get('metadata_sorting', False))}"
    )


def _normalize_rule(rule: dict) -> dict:
    ext = str(rule.get("ext", "")).strip().lower()
    if ext and not ext.startswith("."):
        ext = f".{ext}"
    pattern = str(rule.get("pattern", "")).strip()

    on_duplicate = str(rule.get("on_duplicate", "rename")).strip().lower()
    if on_duplicate not in {"skip", "rename", "overwrite"}:
        on_duplicate = "rename"

    return {
        "ext": ext,
        "pattern": pattern,
        "dest": str(rule.get("dest", "")).strip(),
        "date_subfolders": bool(rule.get("date_subfolders", False)),
        "on_duplicate": on_duplicate,
        "metadata_sorting": bool(rule.get("metadata_sorting", False)),
    }


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        default_data = _build_default_config()
        save_config(default_data)
        return default_data

    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        default_data = _build_default_config()
        save_config(default_data)
        return default_data

    sources = [str(path).strip() for path in raw.get("sources", []) if str(path).strip()]
    rules = [_normalize_rule(rule) for rule in raw.get("rules", []) if isinstance(rule, dict)]
    run_at_startup = bool(raw.get("run_at_startup", False))
    auto_unzip = bool(raw.get("auto_unzip", False))
    archive_dest = str(raw.get("archive_dest", DEFAULT_CONFIG["archive_dest"])).strip() or DEFAULT_CONFIG["archive_dest"]
    cleanup_enabled = bool(raw.get("cleanup_enabled", False))
    cleanup_folders = [str(path).strip() for path in raw.get("cleanup_folders", []) if str(path).strip()]
    cleanup_days = min(365, max(1, int(raw.get("cleanup_days", 30) or 30)))
    cleanup_recursive = bool(raw.get("cleanup_recursive", False))
    disabled_default_sources = {str(path).strip() for path in raw.get("disabled_default_sources", []) if str(path).strip()}
    disabled_default_rules = {str(sig).strip() for sig in raw.get("disabled_default_rules", []) if str(sig).strip()}

    merged_sources = []
    seen_sources = set()
    for src in DEFAULT_CONFIG["sources"]:
        if src in disabled_default_sources:
            continue
        if src not in seen_sources:
            merged_sources.append(src)
            seen_sources.add(src)
    for src in sources:
        if src not in seen_sources:
            merged_sources.append(src)
            seen_sources.add(src)

    merged_rules = []
    seen_rule_signatures = set()
    for rule in DEFAULT_CONFIG["rules"]:
        signature = _rule_signature(rule)
        if signature in disabled_default_rules:
            continue
        if signature not in seen_rule_signatures:
            merged_rules.append(rule)
            seen_rule_signatures.add(signature)
    for rule in rules:
        signature = _rule_signature(rule)
        if signature not in seen_rule_signatures:
            merged_rules.append(rule)
            seen_rule_signatures.add(signature)

    return {
        "sources": merged_sources,
        "rules": merged_rules,
        "run_at_startup": run_at_startup,
        "auto_unzip": auto_unzip,
        "archive_dest": archive_dest,
        "cleanup_enabled": cleanup_enabled,
        "cleanup_folders": cleanup_folders,
        "cleanup_days": cleanup_days,
        "cleanup_recursive": cleanup_recursive,
        "disabled_default_sources": list(disabled_default_sources),
        "disabled_default_rules": list(disabled_default_rules),
    }


def save_config(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    normalized_sources = [str(path).strip() for path in data.get("sources", []) if str(path).strip()]
    normalized_rules = [_normalize_rule(rule) for rule in data.get("rules", []) if isinstance(rule, dict)]

    current_source_set = set(normalized_sources)
    default_source_set = set(DEFAULT_CONFIG["sources"])
    disabled_default_sources = sorted(default_source_set - current_source_set)

    current_rule_sigs = {_rule_signature(rule) for rule in normalized_rules}
    default_rule_sigs = {_rule_signature(rule) for rule in DEFAULT_CONFIG["rules"]}
    disabled_default_rules = sorted(default_rule_sigs - current_rule_sigs)

    normalized = {
        "sources": normalized_sources,
        "rules": normalized_rules,
        "run_at_startup": bool(data.get("run_at_startup", False)),
        "auto_unzip": bool(data.get("auto_unzip", False)),
        "archive_dest": str(data.get("archive_dest", DEFAULT_CONFIG["archive_dest"])).strip() or DEFAULT_CONFIG["archive_dest"],
        "cleanup_enabled": bool(data.get("cleanup_enabled", False)),
        "cleanup_folders": [str(path).strip() for path in data.get("cleanup_folders", []) if str(path).strip()],
        "cleanup_days": min(365, max(1, int(data.get("cleanup_days", 30) or 30))),
        "cleanup_recursive": bool(data.get("cleanup_recursive", False)),
        "disabled_default_sources": disabled_default_sources,
        "disabled_default_rules": disabled_default_rules,
    }
    CONFIG_PATH.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
