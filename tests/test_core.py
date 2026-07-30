from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from video_organizer.core import build_plan, resolve_single_product_mode
from video_organizer.dates import detect_from_root, parse_date
from video_organizer.operations import build_undo_plan, execute_plan, execute_undo


def touch(path: Path, mtime: int | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    if mtime is not None:
        os.utime(path, ns=(mtime, mtime))


def test_date_detection_and_manual_input(tmp_path):
    assert detect_from_root(Path("D:/7.11剪辑")).display == "7.11"
    assert detect_from_root(Path("D:/12.3剪辑")).folder == "1203"
    assert detect_from_root(Path("D:/当天剪辑")) is None
    assert parse_date("6.26").folder == "0626"


def test_chinese_space_existing_folder_sequence_and_skip(tmp_path):
    root = tmp_path / "7.11 剪辑"
    product = root / "青皮 蜜梨"
    touch(product / "中文 视频2.mp4", 2_000)
    touch(product / "中文 视频10.mov", 2_000)
    touch(product / "最早.avi", 1_000)
    touch(product / "0711" / "向-7.11-青皮 蜜梨1.mp4")
    touch(product / "0711" / "向-7.11-青皮 蜜梨2.mov")
    touch(product / "向-7.11-青皮 蜜梨99.mp4")  # 根层级已符合格式，也跳过
    plan = build_plan(root, "7.11", "0711")
    assert [p.old_name for p in plan] == ["最早.avi", "中文 视频2.mp4", "中文 视频10.mov"]
    assert [p.sequence for p in plan] == [3, 4, 5]
    assert all(p.target.parent.name == "0711" for p in plan)


def test_execute_never_overwrites_and_continues_after_failure(tmp_path):
    root = tmp_path / "7.11剪辑"
    product = root / "贝贝南瓜"
    touch(product / "a.mp4", 1_000)
    touch(product / "b.mp4", 2_000)
    plan = build_plan(root, "7.11", "0711")
    # 扫描后人为制造第一个目标冲突，模拟单文件失败
    touch(plan[0].target)
    json_log, csv_log = execute_plan(root, plan)
    assert plan[0].status == "失败"
    assert plan[0].source.exists()  # 原文件保留
    assert plan[1].status == "成功"
    assert plan[1].target.exists()
    assert csv_log.exists() and json_log.exists()


def test_execute_and_undo_roundtrip_and_undo_collision(tmp_path):
    root = tmp_path / "7.11剪辑"
    source = root / "牛油果" / "原 视频.webm"
    touch(source)
    plan = build_plan(root, "7.11", "0711")
    log, _ = execute_plan(root, plan)
    assert not source.exists() and plan[0].target.exists()
    undo = build_undo_plan(log)
    execute_undo(root, undo)
    assert source.exists() and not plan[0].target.exists()

    plan2 = build_plan(root, "7.11", "0711")
    log2, _ = execute_plan(root, plan2)
    undo2 = build_undo_plan(log2)
    touch(source)  # 恢复位置被占用
    execute_undo(root, undo2)
    assert undo2[0].status == "撤销失败"
    assert undo2[0].source.exists()  # 整理后文件仍保留


def test_date_product_folder_and_root_files_ignored(tmp_path):
    root = tmp_path / "7.11剪辑"
    touch(root / "根目录视频.mp4")
    touch(root / "0711" / "not-product.mp4")
    touch(root / ".hidden" / "hidden.mp4")
    touch(root / "青皮蜜梨" / "new.m4v")
    plan = build_plan(root, "7.11", "0711")
    assert len(plan) == 1 and plan[0].product == "青皮蜜梨"


def test_single_product_folder_scans_direct_videos(tmp_path):
    root = tmp_path / "紫山药"
    touch(root / "紫山药素材1.mp4", 1_000)
    touch(root / "紫山药素材2.mov", 2_000)
    plan = build_plan(root, "7.21", "0721", single_product=True)
    assert [item.product for item in plan] == ["紫山药", "紫山药"]
    assert [item.new_name for item in plan] == [
        "向-7.21-紫山药1.mp4",
        "向-7.21-紫山药2.mov",
    ]
    assert all(item.target.parent == root / "0721" for item in plan)


def test_scan_mode_is_corrected_from_actual_layout(tmp_path):
    daily_root = tmp_path / "7.22剪辑"
    touch(daily_root / "紫山药" / "素材.mp4")
    assert resolve_single_product_mode(daily_root, requested_single=True) is False

    product_root = tmp_path / "紫山药单品"
    touch(product_root / "素材.mp4")
    assert resolve_single_product_mode(product_root, requested_single=False) is True


def test_invalid_product_char_is_cleaned_in_target(tmp_path):
    # 冒号不能在 Windows 文件夹名中实际创建，直接覆盖 Plan 所依赖的清理函数测试。
    from video_organizer.naming import clean_component
    assert clean_component('产品:测试?') == "产品_测试_"
