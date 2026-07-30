from __future__ import annotations

import re

INVALID_WINDOWS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def clean_component(value: str, fallback: str = "未命名") -> str:
    value = INVALID_WINDOWS_CHARS.sub("_", value).rstrip(" .")
    if not value:
        value = fallback
    if value.upper() in RESERVED:
        value = f"_{value}"
    return value


def natural_key(value: str):
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", value)]


def organized_pattern(date_text: str, product: str) -> re.Pattern:
    return re.compile(rf"^向-{re.escape(clean_component(date_text))}-{re.escape(clean_component(product))}(\d+)$", re.I)
