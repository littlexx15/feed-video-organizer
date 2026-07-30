from __future__ import annotations

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Callable

from .models import PlanItem

Progress = Callable[[int, int, PlanItem], None]


def safe_move(source: Path, target: Path) -> None:
    """同盘原子移动；目标存在时绝不覆盖。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"目标文件已存在：{target}")
    os.rename(source, target)


def _log_paths(root: Path) -> tuple[Path, Path]:
    log_dir = root / "整理日志"
    log_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return log_dir / f"整理记录_{stamp}.json", log_dir / f"整理记录_{stamp}.csv"


def execute_plan(root: Path, plan: list[PlanItem], progress: Progress | None = None) -> tuple[Path, Path]:
    json_path, csv_path = _log_paths(root)
    executed_at = datetime.now().isoformat(timespec="seconds")
    records = []
    total = len(plan)
    for index, item in enumerate(plan, 1):
        try:
            if not item.source.is_file():
                raise FileNotFoundError(f"原文件不存在：{item.source}")
            safe_move(item.source, item.target)
            item.status, item.error = "成功", ""
        except Exception as exc:  # 单个失败不影响后续文件
            item.status, item.error = "失败", str(exc)
        record = item.to_dict()
        record["executed_at"] = executed_at
        records.append(record)
        if progress:
            progress(index, total, item)
    payload = {"kind": "organize", "root": str(root), "executed_at": executed_at, "items": records}
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["source", "target", "old_name", "new_name", "product", "date_text", "executed_at", "status", "error"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    return json_path, csv_path


def latest_log(root: Path) -> Path | None:
    log_dir = root / "整理日志"
    logs = sorted(log_dir.glob("整理记录_*.json"), key=lambda p: p.stat().st_mtime_ns, reverse=True) if log_dir.is_dir() else []
    return logs[0] if logs else None


def build_undo_plan(log_path: Path) -> list[PlanItem]:
    payload = json.loads(log_path.read_text(encoding="utf-8"))
    result = []
    for record in payload.get("items", []):
        if record.get("status") != "成功":
            continue
        result.append(PlanItem(
            product=record["product"], source=Path(record["target"]), target=Path(record["source"]),
            old_name=record["new_name"], new_name=record["old_name"], date_text=record["date_text"],
            sequence=int(record["sequence"]), status="待撤销",
        ))
    return result


def execute_undo(root: Path, plan: list[PlanItem], progress: Progress | None = None) -> Path:
    log_dir = root / "整理日志"
    log_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = log_dir / f"撤销记录_{stamp}.json"
    for index, item in enumerate(plan, 1):
        try:
            safe_move(item.source, item.target)
            item.status, item.error = "撤销成功", ""
        except Exception as exc:
            item.status, item.error = "撤销失败", str(exc)
        if progress:
            progress(index, len(plan), item)
    path.write_text(json.dumps({"kind": "undo", "items": [i.to_dict() for i in plan]}, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
