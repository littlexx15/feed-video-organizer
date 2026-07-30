from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from video_organizer.ui import MainWindow


def test_settings_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path))
    app = QApplication.instance() or QApplication([])
    settings_file = str(tmp_path / "settings.ini")
    first = MainWindow(QSettings(settings_file, QSettings.IniFormat))
    first.show()
    first.root_edit.setText(str(tmp_path / "中文 路径"))
    first.date_edit.setText("7.11")
    first.folder_edit.setText("0711")
    first.single_product_check.setChecked(True)
    first.close()
    app.processEvents()
    second = MainWindow(QSettings(settings_file, QSettings.IniFormat))
    second.show()
    assert second.root_edit.text() == str(tmp_path / "中文 路径")
    assert second.date_edit.text() == "7.11"
    assert second.folder_edit.text() == "0711"
    assert second.single_product_check.isChecked()
    second.close()
    app.processEvents()
