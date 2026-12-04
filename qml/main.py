# -*- coding: utf-8 -*-
"""FrogLog 的 Qt Quick / QML 入口。

第一阶段预览：首页 / 记忆库 / 复习。先验证 QML 的触摸滚动、TextArea
选区和键盘行为，再逐页迁移。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from backend import Backend  # noqa: E402


def main() -> int:
    app = QGuiApplication(sys.argv)
    app.setApplicationName("FrogLog")
    app.setOrganizationName("FrogLog")
    font = QFont("Noto Sans CJK SC")
    font.setPixelSize(15)
    app.setFont(font)

    engine = QQmlApplicationEngine()
    backend = Backend()
    backend.setParent(app)
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
