# -*- coding: utf-8 -*-
"""底部导航栏三个加高方案效果图。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt, QSize
from PySide6.QtGui import QColor, QFont, QPainter, QPen

app = QApplication(sys.argv)
import theme
import widgets as W

W.set_tokens(theme.theme_tokens("anki-mint"))
T = W.T
DEEP = QColor(T["deep"])
CREAM = QColor("#FFFDF8")
PAGE = QColor(theme.page_bg_color("anki-mint"))

KEYS = [("today", "今日"), ("library", "学库"), ("plan", "征途"), ("insights", "统计")]


def F(size, bold=False, kai=False):
    f = QFont("KaiTi" if kai else theme.FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def text(p, rect, s, f, color, align=Qt.AlignCenter):
    p.setFont(f)
    p.setPen(color)
    p.drawText(rect, align, s)


def draw_icon(p, key, center, size=20, color=CREAM):
    pen = QPen(color, 1.8)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    r = QRectF(center.x() - size / 2, center.y() - size / 2, size, size)
    W.NavButton._icon(p, key, r)


class View(QWidget):
    HEIGHT = 150

    def __init__(self):
        super().__init__()
        self.setFixedSize(430, self.HEIGHT)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), PAGE)
        text(p, QRectF(16, 8, 400, 22), self.title, F(13, True, True), QColor("#26211A"),
             Qt.AlignLeft | Qt.AlignVCenter)
        self.draw_dock(p)
        text(p, QRectF(16, self.HEIGHT - 20, 400, 16), self.caption, F(9.5),
             QColor("#7A7266"), Qt.AlignLeft | Qt.AlignVCenter)

    title = ""
    caption = ""

    def draw_dock(self, p):
        pass


class DockA(View):
    """A：同一套结构，整体加高（图标更大、选中胶囊更高）。"""
    title = "方案 A · 加高胶囊（保持现有结构）"
    caption = "栏高 44→72，槽位 44→58，选中胶囊 32→46，图标 20→24"

    def draw_dock(self, p):
        y = 40
        r = QRectF(10, y, 410, 72)
        p.setPen(Qt.NoPen); p.setBrush(DEEP)
        p.drawRoundedRect(r, 22, 22)
        w = r.width() / 4
        for i, (key, name) in enumerate(KEYS):
            cx = r.x() + w * i + w / 2
            active = i == 2
            if active:
                p.setBrush(QColor(T["brand_soft"]))
                p.drawRoundedRect(QRectF(cx - 33, r.y() + 9, 66, 46), 15, 15)
            draw_icon(p, key, QPointF(cx, r.y() + 32), 24,
                      QColor(T["brand"]) if active else CREAM)


class DockB(View):
    """B：图标 + 文字，选中项整颗米白胶囊。"""
    title = "方案 B · 图标 + 文字（选中整颗胶囊）"
    caption = "栏高 76；每格 图标 22 + 文字 10px，选中项米白胶囊包住图标和字"

    def draw_dock(self, p):
        y = 38
        r = QRectF(8, y, 414, 76)
        p.setPen(Qt.NoPen); p.setBrush(DEEP)
        p.drawRoundedRect(r, 24, 24)
        w = r.width() / 4
        for i, (key, name) in enumerate(KEYS):
            cx = r.x() + w * i + w / 2
            active = i == 2
            if active:
                p.setBrush(CREAM)
                p.drawRoundedRect(QRectF(cx - 42, r.y() + 7, 84, 62), 18, 18)
            col = QColor(T["brand"]) if active else CREAM
            draw_icon(p, key, QPointF(cx, r.y() + 28), 22, col)
            text(p, QRectF(cx - 40, r.y() + 44, 80, 16), name, F(10.5, True, True), col)


class DockC(View):
    """C：中间主行动凸起圆钮，左右各两格。"""
    title = "方案 C · 中间凸起主按钮"
    caption = "栏高 70；征途做成 56 圆钮上浮 10px，其余三格只放图标"

    def draw_dock(self, p):
        y = 42
        r = QRectF(10, y, 410, 70)
        p.setPen(Qt.NoPen); p.setBrush(DEEP)
        p.drawRoundedRect(r, 24, 24)
        w = r.width() / 4
        for i, (key, name) in enumerate(KEYS):
            cx = r.x() + w * i + w / 2
            if i == 2:
                c = QPointF(cx, r.y() - 2)
                p.setPen(QPen(CREAM, 4))
                p.setBrush(QColor(T["brand"]))
                p.drawEllipse(c, 28, 28)
                draw_icon(p, key, c, 24, CREAM)
            else:
                draw_icon(p, key, QPointF(cx, r.y() + 35), 24, CREAM)


class AllShot(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 60 + 3 * 150)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        text(p, QRectF(16, 8, 400, 24), "底部导航 · 三个加高方案（选中「征途」）", F(13, True, True),
             QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        for i, cls in enumerate((DockA, DockB, DockC)):
            sub = cls()
            sub.render(p, QPointF(0, 40 + i * 150).toPoint())


for cls, name in ((DockA, "nav-a"), (DockB, "nav-b"), (DockC, "nav-c")):
    w = cls(); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"{name}.png"))
w = AllShot(); w.show(); app.processEvents()
w.grab().save(os.path.join(APP, "shots", "nav-all.png"))
print("saved")
