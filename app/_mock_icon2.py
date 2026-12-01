# -*- coding: utf-8 -*-
"""统计图标：四个全新方向（3 倍放大预览）。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF

app = QApplication(sys.argv)
import theme
import widgets as W

W.set_tokens(theme.theme_tokens("anki-mint"))
DEEP = QColor(W.T["deep"])
CREAM = QColor("#FFFDF8")
S = 72


def draw_pie(p, r, col):
    w, h = r.width(), r.height()
    box = QRectF(r.left() + w * 0.10, r.top() + h * 0.10, w * 0.80, h * 0.80)
    p.setPen(QPen(col, 4.4))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(box)
    path = QPainterPath(box.center())
    path.arcTo(box, 90, -90)
    path.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    p.drawPath(path)


def draw_stairs(p, r, col):
    w, h = r.width(), r.height()
    pts = [(0.12, 0.82), (0.36, 0.82), (0.36, 0.58), (0.60, 0.58),
           (0.60, 0.34), (0.84, 0.34), (0.84, 0.16)]
    p.setPen(QPen(col, 4.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline(QPolygonF([QPointF(r.left() + w * fx, r.top() + h * fy)
                              for fx, fy in pts]))


def draw_dots(p, r, col):
    w, h = r.width(), r.height()
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    for fx, fy, fr in ((0.22, 0.78, 0.085), (0.50, 0.55, 0.125), (0.80, 0.24, 0.165)):
        p.drawEllipse(QPointF(r.left() + w * fx, r.top() + h * fy), w * fr, w * fr)


def draw_gauge(p, r, col):
    w, h = r.width(), r.height()
    box = QRectF(r.left() + w * 0.08, r.top() + h * 0.12, w * 0.84, h * 0.84)
    p.setPen(QPen(col, 4.6, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(box, 200 * 16, 140 * 16)          # 外圈左弧
    p.setPen(QPen(col, 4.6, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(QRectF(box.adjusted(w * 0.18, h * 0.18, -w * 0.18, -h * 0.18)),
              340 * 16, 140 * 16)               # 内圈右弧
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    p.drawEllipse(QPointF(r.center()), w * 0.055, w * 0.055)


CANDIDATES = [("饼图", draw_pie), ("阶梯", draw_stairs), ("递增圆点", draw_dots),
              ("双环仪表", draw_gauge)]


class Shot(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 230)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        p.setFont(QFont(theme.FONT, 9))
        p.setPen(QColor("#26211A"))
        p.drawText(QRectF(14, 8, 400, 20), Qt.AlignLeft | Qt.AlignVCenter,
                   "统计图标 · 4 个新方向（3 倍放大，深底为未选中 / 米白为选中）")
        x = 16
        for name, fn in CANDIDATES:
            p.setPen(Qt.NoPen); p.setBrush(DEEP)
            p.drawRoundedRect(QRectF(x, 34, 92, 132), 18, 18)
            fn(p, QRectF(x + 6, 58, 80, 80), CREAM)
            p.setBrush(CREAM)
            p.drawRoundedRect(QRectF(x + 2, 176, 88, 36), 13, 13)
            fn(p, QRectF(x + 8, 180, 28, 28), DEEP)
            p.setFont(QFont(theme.FONT, 9))
            p.setPen(QColor("#5C7A8A"))
            p.drawText(QRectF(x, 22, 92, 12), Qt.AlignCenter, name)
            x += 103


w = Shot(); w.show(); app.processEvents()
w.grab().save(os.path.join(APP, "shots", "icon-variants2.png"))
print("saved")
