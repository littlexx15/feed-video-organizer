import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from video_organizer.ui import MainWindow


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("信息流成片批量整理工具")
    app.setWindowIcon(QIcon(str(resource_path("assets/app_icon.png"))))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
