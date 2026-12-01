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


CANDIDATES = [("折线", draw_trend), ("圆环", draw_ring), ("双柱", draw_two_bars),
              ("框 + 折线", draw_frame_trend)]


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
                    "统计图标 · 4 个简约候选（3 倍放大，圆角胶囊内）")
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
