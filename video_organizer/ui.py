from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton,
    QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from .core import DEFAULT_EXTENSIONS, build_plan, resolve_single_product_mode
from .dates import detect_from_root, parse_date, validate_folder_date
from .models import PlanItem
from .operations import build_undo_plan, execute_plan, execute_undo, latest_log


class MainWindow(QMainWindow):
    HEADERS = ["产品名称", "原文件名", "新文件名", "原路径", "目标路径", "当前状态"]

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.settings = settings or QSettings("LocalTools", "FeedVideoOrganizer")
        self.plan: list[PlanItem] = []
        self.preview_kind = ""
        self.setWindowTitle("信息流成片批量整理工具")
        self.resize(self.settings.value("window_size", self.size()))
        self._build_ui()
        self._restore_settings()

    def _build_ui(self):
        central = QWidget()
        layout = QVBoxLayout(central)
        root_row = QHBoxLayout()
        self.root_edit = QLineEdit()
        self.root_edit.editingFinished.connect(lambda: self.detect_date(force=True))
        browse = QPushButton("浏览…")
        browse.clicked.connect(self.browse_root)
        root_row.addWidget(self.root_edit, 1)
        root_row.addWidget(browse)
        form = QFormLayout()
        form.addRow("根目录", root_row)
        self.detected_label = QLabel("尚未识别")
        form.addRow("自动识别", self.detected_label)
        self.date_edit = QLineEdit()
        self.folder_edit = QLineEdit()
        form.addRow("文件名日期", self.date_edit)
        form.addRow("日期文件夹", self.folder_edit)
        layout.addLayout(form)

        self.single_product_check = QCheckBox("所选目录本身就是产品文件夹（例如 D:\\紫山药）")
        self.single_product_check.setToolTip("勾选后直接扫描所选目录中的视频，并使用目录名作为产品名称")
        layout.addWidget(self.single_product_check)

        ext_row = QHBoxLayout()
        self.ext_checks = {}
        for ext in DEFAULT_EXTENSIONS:
            check = QCheckBox(ext[1:])
            check.setChecked(True)
            self.ext_checks[ext] = check
            ext_row.addWidget(check)
        ext_row.addStretch()
        layout.addLayout(ext_row)

        buttons = QHBoxLayout()
        for text, slot in (("扫描预览", self.scan), ("执行整理", self.execute), ("撤销上一次整理", self.preview_undo), ("打开输出目录", self.open_output)):
            button = QPushButton(text)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 3)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        layout.addWidget(QLabel("运行日志"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log, 1)
        self.setCentralWidget(central)

    def _restore_settings(self):
        self.root_edit.setText(self.settings.value("root", ""))
        self.date_edit.setText(self.settings.value("date_text", ""))
        self.folder_edit.setText(self.settings.value("date_folder", ""))
        self.single_product_check.setChecked(self.settings.value("single_product", False, type=bool))
        saved = set(self.settings.value("extensions", list(DEFAULT_EXTENSIONS)))
        for ext, check in self.ext_checks.items():
            check.setChecked(ext in saved)
        if self.root_edit.text():
            self.detect_date(force=detect_from_root(Path(self.root_edit.text().strip())) is not None)

    def browse_root(self):
        chosen = QFileDialog.getExistingDirectory(self, "选择每日剪辑根目录", self.root_edit.text())
        if chosen:
            self.root_edit.setText(chosen)
            self.detect_date(force=True)
            root = Path(chosen)
            has_direct_video = any(
                p.is_file() and p.suffix.lower() in DEFAULT_EXTENSIONS
                for p in root.iterdir()
            )
            self.single_product_check.setChecked(has_direct_video and detect_from_root(root) is None)

    def detect_date(self, force=False):
        info = detect_from_root(Path(self.root_edit.text().strip()))
        if info:
            self.detected_label.setText(f"{info.display} / {info.folder}")
            if force or not self.date_edit.text():
                self.date_edit.setText(info.display)
            if force or not self.folder_edit.text():
                self.folder_edit.setText(info.folder)
        else:
            self.detected_label.setText("未识别，请手动填写")

    def _inputs(self):
        root = Path(self.root_edit.text().strip())
        info = parse_date(self.date_edit.text())
        if not root.is_dir():
            raise ValueError("请选择有效的根目录")
        if not info or info.display != self.date_edit.text().strip():
            raise ValueError("文件名日期格式应类似 7.11")
        folder = self.folder_edit.text().strip()
        if not validate_folder_date(folder):
            raise ValueError("日期文件夹应为4位数字，例如 0711")
        extensions = [ext for ext, check in self.ext_checks.items() if check.isChecked()]
        if not extensions:
            raise ValueError("请至少选择一种视频格式")
        return root.resolve(), info.display, folder, extensions

    def scan(self):
        try:
            self.detect_date()
            root, date_text, folder, extensions = self._inputs()
            requested_single = self.single_product_check.isChecked()
            single_product = resolve_single_product_mode(root, extensions, requested_single)
            if single_product != requested_single:
                self.single_product_check.setChecked(single_product)
                corrected = "单产品目录" if single_product else "多产品根目录"
                self._append(f"已根据文件位置自动切换为：{corrected}。")
            self.plan = build_plan(root, date_text, folder, extensions, single_product=single_product)
            self.preview_kind = "organize"
            self._show_plan()
            mode = "单产品目录" if single_product else "多产品根目录"
            self._append(f"扫描完成（{mode}）：发现 {len(self.plan)} 个待整理视频。未对文件做任何修改。")
            self.progress.setValue(0)
        except Exception as exc:
            QMessageBox.warning(self, "无法扫描", str(exc))

    def _show_plan(self):
        self.table.setRowCount(len(self.plan))
        for row, item in enumerate(self.plan):
            values = [item.product, item.old_name, item.new_name, str(item.source), str(item.target), item.status]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))

    def execute(self):
        if self.preview_kind == "undo":
            self._execute_undo()
            return
        if self.preview_kind != "organize" or not self.plan:
            QMessageBox.information(self, "请先预览", "请先点击“扫描预览”，确认列表后再执行。")
            return
        answer = QMessageBox.question(self, "确认整理", f"将改名并移动 {len(self.plan)} 个视频，是否继续？")
        if answer != QMessageBox.Yes:
            return
        root = Path(self.root_edit.text()).resolve()
        json_path, csv_path = execute_plan(root, self.plan, self._progress)
        self._show_plan()
        self._append(f"整理完成。日志：{csv_path}")
        QMessageBox.information(self, "完成", f"整理完成。\nCSV日志：{csv_path}\nJSON日志：{json_path}")
        self.preview_kind = "done"

    def preview_undo(self):
        try:
            root, *_ = self._inputs()
            log = latest_log(root)
            if not log:
                raise ValueError("没有找到可撤销的整理日志")
            self.plan = build_undo_plan(log)
            if not self.plan:
                raise ValueError("最近一次日志中没有成功整理的文件")
            self.preview_kind = "undo"
            self._show_plan()
            self._append(f"撤销预览：{len(self.plan)} 个文件。点击“执行整理”并确认后才会恢复。")
        except Exception as exc:
            QMessageBox.warning(self, "无法撤销", str(exc))

    def _execute_undo(self):
        answer = QMessageBox.question(self, "确认撤销", f"将恢复 {len(self.plan)} 个文件；存在同名文件时会跳过。是否继续？")
        if answer != QMessageBox.Yes:
            return
        root = Path(self.root_edit.text()).resolve()
        log = execute_undo(root, self.plan, self._progress)
        self._show_plan()
        self._append(f"撤销完成。日志：{log}")
        QMessageBox.information(self, "撤销完成", f"撤销已完成，详情见：{log}")
        self.preview_kind = "done"

    def _progress(self, current, total, item):
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(current)
        self._append(f"[{current}/{total}] {item.old_name}：{item.status}{(' - ' + item.error) if item.error else ''}")
        QApplication.processEvents()

    def open_output(self):
        path = Path(self.root_edit.text().strip())
        if not path.is_dir():
            QMessageBox.warning(self, "无法打开", "根目录无效")
            return
        if os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def _append(self, message):
        self.log.append(message)

    def closeEvent(self, event: QCloseEvent):
        self.settings.setValue("root", self.root_edit.text())
        self.settings.setValue("date_text", self.date_edit.text())
        self.settings.setValue("date_folder", self.folder_edit.text())
        self.settings.setValue("single_product", self.single_product_check.isChecked())
        self.settings.setValue("extensions", [e for e, c in self.ext_checks.items() if c.isChecked()])
        self.settings.setValue("sort", "mtime_natural_name")
        self.settings.setValue("date_detection", True)
        self.settings.setValue("window_size", self.size())
        self.settings.sync()
        super().closeEvent(event)
