# -*- coding: utf-8 -*-
"""复习页底部（统计 + 评分条）四个设计方案效果图。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPainterPath
import theme

app = QApplication(sys.argv)
T = theme.theme_tokens("anki-mint")
PAPER = QColor("#EAF3EE")
PANEL = QColor("#FFFDF8")
INK = QColor("#26211A")
INK2 = QColor("#6B6357")
INK3 = QColor("#9A9186")
DEEP = QColor("#2F7A4F")

RATES = [
    ("重来", "1 分钟", QColor("#C4562E"), QColor("#FBEAE2")),
    ("困难", "6 分钟", QColor("#A9761C"), QColor("#FBF0DA")),
    ("记住", "11 分钟", QColor("#2F7A4F"), QColor("#E4F1E7")),
    ("轻松", "4 天", QColor("#0F7C86"), QColor("#E0F1F2")),
]


def kai(size, bold=True):
    f = QFont("KaiTi")
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def sans(size, bold=False):
    f = QFont(theme.FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def text(p, rect, s, font, color, align=Qt.AlignCenter):
    p.setFont(font)
    p.setPen(color)
    p.drawText(rect, align, s)


def round_rect(p, rect, radius, fill, border=None, bw=1.0):
    p.setPen(QPen(border, bw) if border else Qt.NoPen)
    p.setBrush(fill)
    p.drawRoundedRect(rect, radius, radius)


def stat_plain(p, cx, y):
    """裸文字统计行：新 20 · 学 9 · 复 0"""
    items = [("新", "20", INK2), ("学", "9", DEEP), ("复", "0", INK3)]
    total = 0
    for k, v, _c in items:
        p.setFont(sans(11.5, False))
        total += p.fontMetrics().horizontalAdvance(k) + 4
        p.setFont(sans(13, True))
        total += p.fontMetrics().horizontalAdvance(v) + 10
    total += 14 * 2 - 10
    x = cx - total / 2
    for i, (k, v, c) in enumerate(items):
        p.setFont(sans(11.5, False)); p.setPen(INK3)
        p.drawText(QRectF(x, y, 30, 20), Qt.AlignVCenter | Qt.AlignLeft, k)
        x += p.fontMetrics().horizontalAdvance(k) + 4
        p.setFont(sans(13, True)); p.setPen(c)
        p.drawText(QRectF(x, y, 30, 20), Qt.AlignVCenter | Qt.AlignLeft, v)
        x += p.fontMetrics().horizontalAdvance(v) + 10
        if i < 2:
            p.setFont(sans(12, True)); p.setPen(QColor("#C9C2B4"))
            p.drawText(QRectF(x, y, 12, 20), Qt.AlignVCenter | Qt.AlignLeft, "·")
            x += 14


class Base(QWidget):
    title = ""
    caption = ""

    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 300)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), PAPER)
        # 纸张点阵
        p.setPen(QPen(QColor(0, 0, 0, 12), 1))
        for x in range(12, self.width(), 22):
            for y in range(12, self.height(), 22):
                p.drawPoint(x, y)
        text(p, QRectF(18, 10, 400, 24), self.title, kai(15), INK, Qt.AlignLeft | Qt.AlignVCenter)
        self.draw(p)
        text(p, QRectF(18, 270, 400, 20), self.caption, sans(10.5), INK3, Qt.AlignLeft | Qt.AlignVCenter)

    def draw(self, p):
        pass


class VariantA(Base):
    """A：整条胶囊四等分，统计裸文字在上"""
    title = "方案 A · 一体胶囊四等分"
    caption = "一条圆角胶囊，四段等宽；上方统计用裸文字 + 中点分隔"

    def draw(self, p):
        stat_plain(p, 215, 52)
        bar = QRectF(20, 92, 390, 104)
        round_rect(p, bar, 22, PANEL)
        w = bar.width() / 4
        for i, (name, gap, c, pastel) in enumerate(RATES):
            r = QRectF(bar.x() + i * w + 6, bar.y() + 6, w - 12, bar.height() - 12)
            round_rect(p, r, 16, pastel)
            text(p, QRectF(r.x(), r.y() + 14, r.width(), 26), name, kai(19), c)
            pill = QRectF(r.center().x() - 30, r.y() + 48, 60, 22)
            round_rect(p, pill, 11, QColor(255, 255, 255, 190))
            text(p, pill, gap, sans(11, True), c)


class VariantB(Base):
    """B：四张独立圆角卡（无边框）"""
    title = "方案 B · 四张独立卡片"
    caption = "四个分开的圆角块，块间 8px 呼吸；当前选择加一层同色描边"

    def draw(self, p):
        stat_plain(p, 215, 50)
        gap = 8
        w = (390 - gap * 3) / 4
        for i, (name, g, c, pastel) in enumerate(RATES):
            x = 20 + i * (w + gap)
            r = QRectF(x, 92, w, 104)
            border = c if i == 2 else None
            round_rect(p, r, 16, pastel, border, 1.6)
            text(p, QRectF(r.x(), r.y() + 14, r.width(), 26), name, kai(18), c)
            text(p, QRectF(r.x(), r.y() + 44, r.width(), 20), g, sans(11, True), c)
            if i == 2:
                text(p, QRectF(r.x(), r.y() + 68, r.width(), 18), "已选", sans(9.5, True), c)


class VariantC(Base):
    """C：主次分明，记住加宽"""
    title = "方案 C · 主次分明（记住加宽）"
    caption = "「记住」占 40% 并略高，其余三等分；常用选项更易点"

    def draw(self, p):
        stat_plain(p, 215, 50)
        y, h = 92, 104
        widths = [86, 86, 156, 86]
        x = 20
        for i, (name, g, c, pastel) in enumerate(RATES):
            w = widths[i]
            grow = 6 if i == 2 else 0
            r = QRectF(x + 4, y - grow, w - 8, h + grow * 2)
            round_rect(p, r, 18, pastel)
            text(p, QRectF(r.x(), r.y() + 14, r.width(), 26), name, kai(19 if i == 2 else 17), c)
            pill = QRectF(r.center().x() - 30, r.y() + 50, 60, 22)
            round_rect(p, pill, 11, QColor(255, 255, 255, 190))
            text(p, pill, g, sans(10.5, True), c)
            x += w


class VariantD(Base):
    """D：键盘条，细线分隔"""
    title = "方案 D · 键盘条 + 细线分隔"
    caption = "整条纸色底、四段用 1px 细线分隔；统计收成右上角小字"

    def draw(self, p):
        bar = QRectF(20, 78, 390, 112)
        round_rect(p, bar, 20, PANEL)
        w = bar.width() / 4
        for i, (name, g, c, pastel) in enumerate(RATES):
            r = QRectF(bar.x() + i * w, bar.y(), w, bar.height())
            text(p, QRectF(r.x(), r.y() + 18, r.width(), 28), name, kai(19), c)
            pill = QRectF(r.center().x() - 31, r.y() + 56, 62, 24)
            round_rect(p, pill, 12, pastel)
            text(p, pill, g, sans(11, True), c)
            if i > 0:
                p.setPen(QPen(QColor("#E4DDD0"), 1))
                p.drawLine(QPointF(r.x(), r.y() + 20), QPointF(r.x(), r.bottom() - 20))
        # 统计右上
        text(p, QRectF(250, 46, 160, 20), "新 20  学 9  复 0", sans(11, False), INK3,
             Qt.AlignRight | Qt.AlignVCenter)


for cls, name in ((VariantA, "review-bar-a"), (VariantB, "review-bar-b"),
                  (VariantC, "review-bar-c"), (VariantD, "review-bar-d")):
    w = cls(); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"{name}.png"))
print("saved 4")
