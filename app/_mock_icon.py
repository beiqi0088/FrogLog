# -*- coding: utf-8 -*-
"""统计图标：几个简约候选（3 倍放大预览）。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF

app = QApplication(sys.argv)
import theme
import widgets as W

W.set_tokens(theme.theme_tokens("anki-mint"))
DEEP = QColor(W.T["deep"])
CREAM = QColor("#FFFDF8")

S = 72          # 3 倍图标画布


def draw_trend(p, r, col):
    pts = [(0.16, 0.74), (0.42, 0.44), (0.64, 0.58), (0.88, 0.26)]
    p.setPen(QPen(col, 5.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline(QPolygonF([QPointF(r.left() + r.width() * fx, r.top() + r.height() * fy)
                              for fx, fy in pts]))


def draw_ring(p, r, col):
    p.setPen(QPen(col, 5.4, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(r.left() + 10, r.top() + 10, r.width() - 20, r.height() - 20),
              60 * 16, 260 * 16)


def draw_two_bars(p, r, col):
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    bw = r.width() * 0.22
    for fx, fh in ((0.36, 0.42), (0.64, 0.78)):
        bh = r.height() * fh
        base = r.top() + r.height() * 0.82
        p.drawRoundedRect(QRectF(r.left() + r.width() * fx - bw / 2, base - bh, bw, bh),
                          bw * 0.45, bw * 0.45)


def draw_frame_trend(p, r, col):
    p.setPen(QPen(col, 4.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(r.left() + 8, r.top() + 8, r.width() - 16, r.height() - 16),
                      8, 8)
    pts = [(0.30, 0.62), (0.46, 0.44), (0.60, 0.54), (0.74, 0.34)]
    p.drawPolyline(QPolygonF([QPointF(r.left() + r.width() * fx, r.top() + r.height() * fy)
                              for fx, fy in pts]))


def draw_axis_line(p, r, col):
    w, h = r.width(), r.height()
    ax, ay = r.left() + w * 0.16, r.top() + h * 0.84
    p.setPen(QPen(col, 4.0, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(ax, r.top() + h * 0.16), QPointF(ax, ay))
    p.drawLine(QPointF(ax, ay), QPointF(r.left() + w * 0.92, ay))
    pts = [(0.30, 0.66), (0.54, 0.44), (0.80, 0.30)]
    p.setPen(QPen(col, 5.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(QPolygonF([QPointF(r.left() + w * fx, r.top() + h * fy)
                              for fx, fy in pts]))
    p.setPen(Qt.NoPen); p.setBrush(col)
    for fx, fy in pts:
        p.drawEllipse(QPointF(r.left() + w * fx, r.top() + h * fy), w * 0.055, w * 0.055)
    p.setPen(QPen(col, 3.0, Qt.DashLine))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(r.left() + w * 0.80, r.top() + h * 0.34),
               QPointF(r.left() + w * 0.80, ay - h * 0.04))


def draw_bars_line(p, r, col):
    w, h = r.width(), r.height()
    base = r.top() + h * 0.84
    p.setPen(Qt.NoPen); p.setBrush(col)
    bw = w * 0.15
    for fx, fh in ((0.30, 0.30), (0.52, 0.46), (0.74, 0.62)):
        bh = h * fh
        p.drawRoundedRect(QRectF(r.left() + w * fx - bw / 2, base - bh, bw, bh),
                          bw * 0.45, bw * 0.45)
    p.setPen(QPen(col, 3.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline(QPolygonF([
        QPointF(r.left() + w * 0.30, base - h * 0.42),
        QPointF(r.left() + w * 0.52, base - h * 0.60),
        QPointF(r.left() + w * 0.74, base - h * 0.76)]))


def draw_ring_bars(p, r, col):
    w, h = r.width(), r.height()
    p.setPen(QPen(col, 4.2, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(r.left() + 4, r.top() + 4, w - 8, h - 8), 40 * 16, 280 * 16)
    p.setPen(Qt.NoPen); p.setBrush(col)
    bw = w * 0.10
    base = r.top() + h * 0.70
    for fx, fh in ((0.36, 0.16), (0.50, 0.28), (0.64, 0.40)):
        p.drawRoundedRect(QRectF(r.left() + w * fx - bw / 2, base - h * fh, bw, h * fh),
                          bw * 0.45, bw * 0.45)


CANDIDATES = [("坐标轴 + 折线点", draw_axis_line), ("三柱 + 折线", draw_bars_line),
              ("圆环 + 三柱", draw_ring_bars)]


class Shot(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 220)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        p.setFont(QFont(theme.FONT, 9))
        p.setPen(QColor("#26211A"))
        p.drawText(QRectF(14, 8, 400, 20), Qt.AlignLeft | Qt.AlignVCenter,
                    "统计图标 · 3 个更丰富的候选（3 倍放大）")
        x = 16
        for name, fn in CANDIDATES:
            # 未选中（深底 + 米白图标）
            p.setPen(Qt.NoPen); p.setBrush(DEEP)
            p.drawRoundedRect(QRectF(x, 40, 92, 120), 18, 18)
            fn(p, QRectF(x + 10, 64, S, S), CREAM)
            # 选中（米白胶囊 + 主题色图标）
            p.setBrush(CREAM)
            p.drawRoundedRect(QRectF(x + 2, 166, 88, 34), 12, 12)
            fn(p, QRectF(x + 2 + 5, 168, 24, 24), DEEP)
            p.setFont(QFont(theme.FONT, 9))
            p.setPen(QColor("#5C7A8A"))
            p.drawText(QRectF(x, 28, 92, 14), Qt.AlignCenter, name)
            x += 103


w = Shot(); w.show(); app.processEvents()
w.grab().save(os.path.join(APP, "shots", "icon-variants.png"))
print("saved")
