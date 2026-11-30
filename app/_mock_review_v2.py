# -*- coding: utf-8 -*-
"""复习底部第二轮方案：刻度 / 书签 / 票据，三个概念 + 对比图。"""
import os, sys, math
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import (QColor, QFont, QPainter, QPainterPath, QPen, QBrush,
                           QLinearGradient)

app = QApplication(sys.argv)
import theme

SKIN = dict(bg="#B3E5FC", accent="#E91E63", label="#1F3A45", sub="#5C7A8A",
            bar="#FFFFFF", paper="#FFFDF8")

RATES = [("重来", "1 分钟", QColor("#C4562E")),
         ("困难", "6 分钟", QColor("#A9761C")),
         ("记住", "11 分钟", QColor("#2F7A4F")),
         ("轻松", "4 天", QColor("#0F7C86"))]


def F(size, bold=False, kai=False):
    f = QFont("KaiTi" if kai else theme.FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def T(p, rect, s, f, color, align=Qt.AlignCenter):
    p.setFont(f)
    p.setPen(color)
    p.drawText(rect, align, s)


def soft(c: QColor, sat=0.34, val=252, alpha=255):
    h, s, v, a = c.getHsv()
    out = QColor()
    out.setHsv(h, int(s * sat), val, alpha)
    return out


def rr(p, r, rad, fill, border=None, bw=1.0):
    p.setPen(QPen(border, bw) if border else Qt.NoPen)
    p.setBrush(fill if isinstance(fill, (QBrush, QColor)) else QColor(fill))
    p.drawRoundedRect(r, rad, rad)


def page_base(p, w=430, h=300, sk=None):
    p.setRenderHint(QPainter.Antialiasing)
    sk = sk or SKIN
    p.fillRect(QRectF(0, 0, w, h), QColor(sk["bg"]))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 46))
    p.drawRect(QRectF(0, 0, w, 42))
    T(p, QRectF(14, 6, 120, 28), "‹ 复习", F(13, True, True), QColor(sk["label"]),
      Qt.AlignLeft | Qt.AlignVCenter)
    T(p, QRectF(300, 6, 116, 28), "02:55", F(13, True), QColor(sk["label"]),
      Qt.AlignRight | Qt.AlignVCenter)
    card = QRectF(14, 52, w - 28, 132)
    rr(p, card, 18, QColor(sk["paper"]))
    T(p, QRectF(30, 62, 300, 20), "人类能存活下来并站在自然界顶端…", F(12.5, True),
      QColor(sk["label"]), Qt.AlignLeft | Qt.AlignVCenter)
    for i, s in enumerate(("A. 体内天然携带的自私的基因", "B. 工具的制造", "C. 群体的协作")):
        r = QRectF(30, 90 + i * 28, w - 60, 24)
        soft_border = QColor(sk["accent"]); soft_border.setAlpha(70)
        rr(p, r, 11, QColor(255, 255, 255, 238), border=soft_border, bw=1.0)
        T(p, QRectF(r.x() + 11, r.y(), r.width() - 22, r.height()), s, F(10.5),
          QColor(sk["label"]), Qt.AlignLeft | Qt.AlignVCenter)


def footnote(p, y=286, sk=None):
    sk = sk or SKIN
    T(p, QRectF(0, y - 12, 430, 16), "今日　新 20　·　学 9　·　复 0", F(9.5),
      QColor(sk["sub"]))


# ---------------------------------------------------------------- 方案 A 刻度
def concept_tick(p):
    page_base(p)
    track = QRectF(28, 214, 374, 6)
    g = QLinearGradient(track.x(), 0, track.right(), 0)
    g.setColorAt(0.0, soft(RATES[0][2], 0.5))
    g.setColorAt(0.35, soft(RATES[1][2], 0.5))
    g.setColorAt(0.68, soft(RATES[2][2], 0.5))
    g.setColorAt(1.0, soft(RATES[3][2], 0.5))
    rr(p, track, 3, QBrush(g))
    for i, (name, gap, c) in enumerate(RATES):
        cx = track.x() + track.width() * (0.125 + i * 0.25)
        cy = track.center().y()
        sel = (i == 2)
        r = 21 if sel else 17
        p.setPen(QPen(QColor(255, 255, 255), 0 if sel else 3))
        del p  # placeholder to keep single painter
        return
    return


def draw_tick(p, sel=2, sk=None):
    sk = sk or SKIN
    page_base(p, sk=sk)
    y = 214
    track = QRectF(30, y, 370, 4)
    g = QLinearGradient(track.x(), 0, track.right(), 0)
    for i, (_n, _g, c) in enumerate(RATES):
        g.setColorAt(i / 3, soft(c, 0.55))
    rr(p, track, 2, QBrush(g))
    for i, (name, gap, c) in enumerate(RATES):
        cx = track.x() + track.width() * (0.125 + i * 0.25)
        sel_i = (i == sel)
        # 节点
        p.setPen(QPen(QColor(sk["bar"]), 0))
        p.setBrush(QColor(255, 255, 255) if not sel_i else c)
        if sel_i:
            # 选中节点加一圈白边，深色皮肤上也看得清
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 235))
            p.drawEllipse(QPointF(cx, track.center().y()), 15.5, 15.5)
        p.setPen(QPen(c, 2.4))
        p.setBrush(QColor(255, 255, 255) if not sel_i else c)
        p.drawEllipse(QPointF(cx, track.center().y()), 13 if sel_i else 10, 13 if sel_i else 10)
        # 汉字
        T(p, QRectF(cx - 40, y + 18, 80, 20), name, F(15 if sel_i else 14, True, True),
          c if not sel_i else c)
        # 间隔
        T(p, QRectF(cx - 44, y + 38, 88, 16), gap, F(9.5), QColor(sk["sub"]))
    footnote(p, sk=sk)


# ---------------------------------------------------------------- 方案 B 书签
def draw_bookmark(p, sel=2):
    page_base(p)
    n = 4
    gap = 8
    w = (430 - 28 - gap * 3) / n
    for i, (name, g, c) in enumerate(RATES):
        x = 14 + i * (w + gap)
        h = 66
        y = 208 if i == sel else 212
        if i == sel:
            h = 74
        path = QPainterPath()
        rad = 14
        path.addRoundedRect(QRectF(x, y, w, h - 10), rad, rad)
        # 书签下沿的缺口
        notch = QPainterPath()
        cx = x + w / 2
        notch.moveTo(cx - 9, y + h - 10)
        notch.lineTo(cx, y + h)
        notch.lineTo(cx + 9, y + h - 10)
        notch.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(c if i == sel else soft(c, 0.30))
        p.drawPath(path)
        p.drawPath(notch)
        if i == sel:
            p.setPen(QPen(QColor(255, 255, 255, 90), 1.2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(x + 1, y + 1, w - 2, h - 12), rad - 1, rad - 1)
        fg = QColor("#FFFFFF") if i == sel else QColor(c).darker(115)
        T(p, QRectF(x, y + 12, w, 22), name, F(16, True, True), fg)
        T(p, QRectF(x, y + 36, w, 16), g, F(9.5, True), fg)
    footnote(p)


# ---------------------------------------------------------------- 方案 C 票据
def draw_ticket(p, sel=2):
    page_base(p)
    gap = 7
    w = (430 - 28 - gap * 3) / 4
    for i, (name, g, c) in enumerate(RATES):
        x = 14 + i * (w + gap)
        y, h = 206, 70
        r = QRectF(x, y, w, h)
        sel_i = i == sel
        rr(p, r, 10, c if sel_i else QColor(255, 255, 255, 244))
        # 票根虚线
        p.setPen(QPen(QColor(255, 255, 255, 150) if sel_i else QColor(c), 1.0, Qt.DashLine))
        p.drawLine(QPointF(x + w - 14, y + 8), QPointF(x + w - 14, y + h - 8))
        # 上下半圆缺口
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(SKIN["bar"]))
        p.drawEllipse(QPointF(x + w - 14, y), 4, 4)
        p.drawEllipse(QPointF(x + w - 14, y + h), 4, 4)
        fg = QColor("#FFFFFF") if sel_i else c
        T(p, QRectF(x, y + 12, w - 16, 24), name, F(16, True, True), fg)
        T(p, QRectF(x, y + 38, w - 16, 16), g, F(9.5, True), fg)
        if sel_i:
            T(p, QRectF(x, y + 54, w - 16, 12), "本期", F(8.5, True), QColor(255, 255, 255, 200))
    footnote(p)


SEL = 2
CONCEPTS = [("刻度四节点", draw_tick), ("书签条", draw_bookmark), ("票据条", draw_ticket)]


class Shot(QWidget):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.setFixedSize(430, 300)

    def paintEvent(self, e):
        p = QPainter(self)
        self.fn(p, SEL)


class AllShot(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 60 + 300)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        T(p, QRectF(16, 10, 400, 26), "复习底部 · 三个新方向（选中「记住」）", F(13, True, True),
          QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        T(p, QRectF(16, 34, 400, 18), "共同点：统计降为脚注、按钮 ~70px、无黑边框、无阴影",
          F(9.5), QColor("#7A7266"), Qt.AlignLeft | Qt.AlignVCenter)
        x = 0
        p.save()
        p.translate(0, 58)
        draw_tick(p, SEL)
        p.restore()


for i, (name, fn) in enumerate(CONCEPTS):
    w = Shot(fn); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"rv2-{chr(97 + i)}.png"))
print("saved 3")


# ---------------- 三个概念总览 ----------------
class AllThree(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 40 + 3 * 300)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        T(p, QRectF(16, 8, 400, 26), "复习底部 · 三个新方向", F(13, True, True),
          QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        names = ["A · 刻度四节点", "B · 书签条", "C · 票据条"]
        fns = [draw_tick, draw_bookmark, draw_ticket]
        for i, (nm, fn) in enumerate(zip(names, fns)):
            p.save()
            p.translate(0, 40 + i * 300)
            fn(p, SEL)
            p.restore()
            T(p, QRectF(0, 40 + i * 300 + 2, 120, 16), nm, F(9, True),
              QColor("#FFFFFF"))
        p.end()


class SkinGrid(QWidget):
    """刻度方案在 4 套卡片模板上的适配。"""

    SKINS = [
        ("天蓝薰衣", dict(bg="#B3E5FC", accent="#E91E63", label="#1F3A45", sub="#5C7A8A", bar="#FFFFFF", paper="#FFFDF8")),
        ("淡粉紫橙", dict(bg="#FFE5F1", accent="#E65100", label="#3A2530", sub="#9A6A55", bar="#FFFFFF", paper="#FFFDF8")),
        ("豆沙绿语", dict(bg="#C7EDCC", accent="#4F8F9D", label="#2D4B4B", sub="#5F7C74", bar="#FFFFFF", paper="#FDFFF9")),
        ("青柠薄荷", dict(bg="#C7ECEE", accent="#079992", label="#204045", sub="#4E8A8A", bar="#FFFFFF", paper="#FDFFFB")),
    ]

    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 40 + len(self.SKINS) * 300)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        T(p, QRectF(16, 8, 400, 26), "刻度方案 · 4 套卡片模板适配", F(13, True, True),
          QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        for i, (nm, sk) in enumerate(self.SKINS):
            p.save()
            p.translate(0, 40 + i * 300)
            draw_tick(p, SEL, sk)
            p.restore()
        p.end()


for cls, name in ((AllThree, "rv2-all"), (SkinGrid, "rv2-templates")):
    w = cls(); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"{name}.png"))
print("extras saved")
