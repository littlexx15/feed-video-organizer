from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DateInfo:
    display: str
    folder: str


def normalize_date(month: int, day: int) -> DateInfo | None:
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    return DateInfo(f"{month}.{day}", f"{month:02d}{day:02d}")


def parse_date(text: str) -> DateInfo | None:
    """识别 7.11、7-11、7_11、0711 等常见日期。"""
    text = text.strip()
    match = re.search(r"(?<!\d)(1[0-2]|0?[1-9])[.\-_/月](3[01]|[12]\d|0?[1-9])(?:日)?(?!\d)", text)
    if match:
        return normalize_date(int(match.group(1)), int(match.group(2)))
    match = re.search(r"(?<!\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)", text)
    if match:
        return normalize_date(int(match.group(1)), int(match.group(2)))
    return None


def detect_from_root(root: Path) -> DateInfo | None:
    return parse_date(root.name)


def validate_folder_date(text: str) -> bool:
    return bool(re.fullmatch(r"\d{4}", text.strip()))
