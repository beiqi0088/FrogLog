# -*- coding: utf-8 -*-
"""学习调度页移动端重设计：两个方案效果图。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen

app = QApplication(sys.argv)
import theme

T = theme.theme_tokens("anki-lagoon")
DEEP = QColor(T["deep"])
PAGE = QColor(theme.page_bg_color("anki-lagoon"))
CARD = QColor(T["panel"])
INK = QColor(T["ink"])
INK2 = QColor(T["ink2"])
INK3 = QColor(T["ink3"])
BRAND = QColor(T["brand"])
LINE = QColor(T["line"])
FONT = theme.FONT


def F(size, bold=False, kai=False):
    f = QFont("KaiTi" if kai else FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def text(p, r, s, f, c, align=Qt.AlignCenter):
    p.setFont(f)
    p.setPen(c)
    p.drawText(r, align, s)


def rr(p, r, rad, fill, border=None, bw=1.0):
    p.setPen(QPen(border, bw) if border else Qt.NoPen)
    p.setBrush(fill)
    p.drawRoundedRect(r, rad, rad)


W, H = 430, 880
BAND = 86


def page_base(p, title):
    p.setRenderHint(QPainter.Antialiasing)
    p.fillRect(QRectF(0, 0, W, H), PAGE)
    p.fillRect(QRectF(0, 0, W, BAND), DEEP)
    # 返回箭头
    p.setPen(QPen(QColor(255, 253, 248), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline([QPointF(34, 34), QPointF(24, 44), QPointF(34, 54)])
    text(p, QRectF(52, 22, 260, 44), title, F(24, True, True),
         QColor(255, 253, 248), Qt.AlignLeft | Qt.AlignVCenter)


def section(p, y, h, title=None):
    """一张分区卡片，返回卡内起始 y。"""
    if title:
        text(p, QRectF(22, y, 386, 22), title, F(13, True, True), INK,
             Qt.AlignLeft | Qt.AlignVCenter)
        y += 26
    rr(p, QRectF(16, y, W - 32, h), 18, CARD)
    return y


def label_row(p, x, y, label, value, unit="", stepper=True):
    text(p, QRectF(x, y, 150, 46), label, F(15), INK, Qt.AlignLeft | Qt.AlignVCenter)
    if stepper:
        # − 值 +
        mx, vx, px = 236, 258, 362
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["paper2"]))
        p.drawEllipse(QPointF(mx, y + 23), 19, 19)
        p.setPen(QPen(INK2, 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(mx - 7, y + 23), QPointF(mx + 7, y + 23))
        val = f"{value} {unit}".strip()
        text(p, QRectF(vx, y, 88, 46), val, F(15 if len(val) > 4 else 17, True), INK)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["brand_soft"]))
        p.drawEllipse(QPointF(px, y + 23), 19, 19)
        p.setPen(QPen(BRAND, 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(px - 7, y + 23), QPointF(px + 7, y + 23))
        p.drawLine(QPointF(px, y + 16), QPointF(px, y + 30))
    else:
        text(p, QRectF(x + 220, y, 150, 46), value, F(16, True), INK,
             Qt.AlignRight | Qt.AlignVCenter)


def chips_row(p, x, y, labels, active=0, h=40, w=52, gap=6):
    for i, s in enumerate(labels):
        cx = x + i * (w + gap)
        on = i == active
        rr(p, QRectF(cx, y, w, h), 12,
           QColor(T["brand"]) if on else QColor(T["paper2"]))
        text(p, QRectF(cx, y, w, h), s, F(13, True, True),
             QColor("#FFFDF8") if on else INK2)


# ---------------------------------------------------------------- 方案 A
class MockA(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(W, H)

    def paintEvent(self, e):
        p = QPainter(self)
        page_base(p, "学习调度")
        text(p, QRectF(20, BAND + 8, 390, 20), "改动立刻生效 · 新评分按新设置算",
             F(11), INK3, Qt.AlignLeft | Qt.AlignVCenter)
        y = BAND + 34

        # 学习步骤
        y = section(p, y, 100, "学习步骤")
        text(p, QRectF(30, y + 12, 200, 20), "分钟，按顺序排列", F(11.5), INK3,
             Qt.AlignLeft | Qt.AlignVCenter)
        chips_row(p, 30, y + 34, ["1", "10", "+"], active=1, w=54, h=40)
        text(p, QRectF(30, y + 78, 366, 18), "点 + 添加一步，长按删除", F(10.5), INK3,
             Qt.AlignLeft | Qt.AlignVCenter)
        y += 114

        # 间隔与保持率
        y = section(p, y, 4 * 56 + 10, "间隔与保持率")
        rows = [("毕业间隔", "1", "天"), ("简单间隔", "4", "天"),
                ("目标保持率", "90", "%"), ("最大间隔", "36500", "天")]
        for i, (lab, val, unit) in enumerate(rows):
            label_row(p, 32, y + 5 + i * 56, lab, val, unit)
            if i < 3:
                p.setPen(QPen(LINE, 1))
                p.drawLine(QPointF(32, y + 61 + i * 56), QPointF(398, y + 61 + i * 56))
        y += 4 * 56 + 20

        # 每日上限
        y = section(p, y, 2 * 56 + 6, "每日上限")
        for i, (lab, val) in enumerate([("每日新卡", "20"), ("每日复习", "200")]):
            label_row(p, 32, y + 3 + i * 56, lab, val)
        y += 2 * 56 + 16

        # 轻松日
        section(p, y, 72, "轻松日（这些天少排卡）")
        chips_row(p, 24, y + 24, ["一", "二", "三", "四", "五", "六", "日"],
                  active=-1, w=50, h=36)

        # 保存
        rr(p, QRectF(16, H - 76, W - 32, 52), 17, BRAND)
        text(p, QRectF(16, H - 76, W - 32, 52), "保存", F(17, True, True),
             QColor("#FFFDF8"))


# ---------------------------------------------------------------- 方案 B
class MockB(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(W, H)

    def paintEvent(self, e):
        p = QPainter(self)
        page_base(p, "学习调度")
        text(p, QRectF(20, BAND + 8, 390, 20), "点数值打开调节器 · 大按钮更好点",
             F(11), INK3, Qt.AlignLeft | Qt.AlignVCenter)
        y = BAND + 32

        # 学习步骤（大胶囊）
        y = section(p, y, 96, "学习步骤")
        for i, v in enumerate(("1 分钟", "10 分钟")):
            x = 28 + i * 118
            rr(p, QRectF(x, y + 26, 108, 48), 14,
               QColor(T["brand"]) if i else QColor(T["paper2"]))
            text(p, QRectF(x, y + 26, 108, 48), v, F(15, True, True),
                 QColor("#FFFDF8") if i else INK2)
        rr(p, QRectF(28 + 2 * 118, y + 26, 70, 48), 14, QColor(T["paper2"]))
        text(p, QRectF(28 + 2 * 118, y + 26, 70, 48), "＋", F(18, True), INK2)
        y += 96 + 14

        # 2×2 大数值卡
        y = section(p, y, 210, "间隔与保持率")
        cells = [("毕业间隔", "1", "天"), ("简单间隔", "4", "天"),
                 ("保持率", "90", "%"), ("最大间隔", "36500", "天")]
        for i, (lab, val, unit) in enumerate(cells):
            cx = 28 + (i % 2) * 188
            cy = y + 26 + (i // 2) * 92
            rr(p, QRectF(cx, cy, 176, 80), 16, QColor(T["paper2"]))
            text(p, QRectF(cx + 14, cy + 8, 148, 18), lab, F(11.5), INK3,
                 Qt.AlignLeft | Qt.AlignVCenter)
            text(p, QRectF(cx + 14, cy + 26, 100, 40), val, F(24, True), INK,
                 Qt.AlignLeft | Qt.AlignVCenter)
            text(p, QRectF(cx + 108, cy + 40, 56, 20), unit, F(11), INK3,
                 Qt.AlignLeft | Qt.AlignVCenter)
        y += 210 + 14

        # 每日上限
        y = section(p, y, 96, "每日上限")
        for i, (lab, val) in enumerate([("新卡", "20"), ("复习", "200")]):
            cx = 28 + i * 188
            rr(p, QRectF(cx, y + 26, 176, 48), 14, CARD, LINE, 1.0)
            text(p, QRectF(cx + 14, y + 26, 100, 48), lab, F(12.5), INK2,
                 Qt.AlignLeft | Qt.AlignVCenter)
            text(p, QRectF(cx + 90, y + 26, 72, 48), val, F(18, True), INK,
                 Qt.AlignRight | Qt.AlignVCenter)
        y += 96 + 14

        # 轻松日 chips
        y = section(p, y, 92, "轻松日")
        for i in range(7):
            cx = 24 + i * 54
            on = i in (5, 6)
            rr(p, QRectF(cx, y + 30, 46, 40), 12,
               QColor(T["brand"]) if on else QColor(T["paper2"]))
            text(p, QRectF(cx, y + 30, 46, 40), "一二三四五六日"[i],
                 F(13, True, True), QColor("#FFFDF8") if on else INK2)

        rr(p, QRectF(16, H - 76, W - 32, 52), 17, BRAND)
        text(p, QRectF(16, H - 76, W - 32, 52), "保存", F(17, True, True),
             QColor("#FFFDF8"))


for cls, name in ((MockA, "sched-a"), (MockB, "sched-b")):
    w = cls(); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"{name}.png"))
print("saved")
