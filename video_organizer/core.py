from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Iterable

from .models import PlanItem
from .naming import clean_component, natural_key, organized_pattern

DEFAULT_EXTENSIONS = (".mp4", ".mov", ".avi", ".mkv", ".m4v", ".webm")
DATE_FOLDER_RE = re.compile(r"^(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])$")


def is_hidden_or_system(path: Path) -> bool:
    if path.name.startswith("."):
        return True
    if os.name == "nt":
        try:
            attrs = path.stat().st_file_attributes
            return bool(attrs & 0x2 or attrs & 0x4)
        except (AttributeError, OSError):
            pass
    return False


def product_folders(root: Path) -> list[Path]:
    if not root.is_dir():
        raise ValueError("根目录不存在或不是文件夹")
    return sorted(
        (p for p in root.iterdir() if p.is_dir() and not is_hidden_or_system(p) and not DATE_FOLDER_RE.fullmatch(p.name)),
        key=lambda p: natural_key(p.name),
    )


def has_direct_videos(folder: Path, extensions: Iterable[str] = DEFAULT_EXTENSIONS) -> bool:
    allowed = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions}
    try:
        return any(p.is_file() and p.suffix.lower() in allowed for p in folder.iterdir())
    except OSError:
        return False


def resolve_single_product_mode(
    root: Path,
    extensions: Iterable[str] = DEFAULT_EXTENSIONS,
    requested_single: bool = False,
) -> bool:
    """根据实际文件布局自动纠正选错的扫描模式。"""
    direct_video = has_direct_videos(root, extensions)
    child_video = any(has_direct_videos(folder, extensions) for folder in product_folders(root))
    if direct_video and not child_video:
        return True
    if child_video and not direct_video:
        return False
    return requested_single


def _occupied_sequences(output: Path, date_text: str, product: str) -> set[int]:
    occupied: set[int] = set()
    pattern = organized_pattern(date_text, product)
    if output.is_dir():
        for path in output.iterdir():
            if path.is_file():
                match = pattern.fullmatch(path.stem)
                if match:
                    occupied.add(int(match.group(1)))
    return occupied


def build_plan(
    root: Path,
    date_text: str,
    date_folder: str,
    extensions: Iterable[str] = DEFAULT_EXTENSIONS,
    single_product: bool = False,
) -> list[PlanItem]:
    root = root.expanduser().resolve()
    allowed = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions}
    plan: list[PlanItem] = []
    folders = [root] if single_product else product_folders(root)
    for product_dir in folders:
        output = product_dir / date_folder
        product = clean_component(product_dir.name)
        pattern = organized_pattern(date_text, product_dir.name)
        candidates = [
            p for p in product_dir.iterdir()
            if p.is_file() and p.suffix.lower() in allowed and not pattern.fullmatch(p.stem)
        ]
        candidates.sort(key=lambda p: (p.stat().st_mtime_ns, natural_key(p.name)))
        occupied = _occupied_sequences(output, date_text, product_dir.name)
        sequence = 1
        for source in candidates:
            while sequence in occupied:
                sequence += 1
            new_name = f"向-{clean_component(date_text)}-{product}{sequence}{source.suffix}"
            target = output / new_name
            while target.exists() or sequence in occupied:
                sequence += 1
                new_name = f"向-{clean_component(date_text)}-{product}{sequence}{source.suffix}"
                target = output / new_name
            occupied.add(sequence)
            plan.append(PlanItem(product_dir.name, source, target, source.name, new_name, date_text, sequence))
            sequence += 1
    return plan
