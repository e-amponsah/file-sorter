import os
import re


def evaluate_rules(file_path: str, config: dict):
    rules = config.get("rules", [])
    filename = os.path.basename(file_path)
    ext = os.path.splitext(filename)[1].lower()

    for rule in rules:
        rule_ext = str(rule.get("ext", "")).strip().lower()
        if rule_ext and not rule_ext.startswith("."):
            rule_ext = f".{rule_ext}"
        if rule_ext and ext == rule_ext:
            return rule

    for rule in rules:
        pattern = str(rule.get("pattern", "")).strip()
        if not pattern:
            continue
        try:
            if re.search(pattern, filename, re.IGNORECASE):
                return rule
        except re.error:
            continue

    return None
