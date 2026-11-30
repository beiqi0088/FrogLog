# -*- coding: utf-8 -*-
"""复习底部第三版：沿用第一版布局（统计在条内左上 + 四个 pastel 按钮），去掉中间虚线。"""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush

app = QApplication(sys.argv)
import theme

RATES = [("重来", "1 分钟", QColor("#C4562E")),
         ("困难", "6 分钟", QColor("#A9761C")),
         ("记住", "11 分钟", QColor("#2F7A4F")),
         ("轻松", "4 天", QColor("#0F7C86"))]

SKINS = [
    ("天蓝薰衣", "#B3E5FC", "#E91E63", "#1F3A45", "#5C7A8A"),
    ("弥散雾影", "#F0EEF8", "#5C6BC0", "#333333", "#7A7794"),
    ("淡粉紫橙", "#FFE5F1", "#E65100", "#3A2530", "#9A6A55"),
    ("粉彩撞色", "#FFF0F8", "#FF69B4", "#8A0051", "#B06A93"),
    ("绿韵黄调", "#D1F2EB", "#43A047", "#22332B", "#6E8A6A"),
    ("豆沙绿语", "#C7EDCC", "#4F8F9D", "#2D4B4B", "#5F7C74"),
    ("青柠薄荷", "#C7ECEE", "#079992", "#204045", "#4E8A8A"),
]


def F(size, bold=False, kai=False):
    f = QFont("KaiTi" if kai else theme.FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def T(p, rect, s, f, color, align=Qt.AlignCenter):
    p.setFont(f)
    p.setPen(color)
    p.drawText(rect, align, s)


def rr(p, r, rad, fill, border=None, bw=1.0):
    p.setPen(QPen(border, bw) if border else Qt.NoPen)
    p.setBrush(fill if isinstance(fill, QBrush) else QColor(fill))
    p.drawRoundedRect(r, rad, rad)


def pastel(c: QColor) -> QColor:
    h, s, v, a = c.getHsv()
    out = QColor()
    out.setHsv(h, max(16, int(s * 0.40)), 252)
    return out


def draw(p, skin, sel=2):
    nm, bg, accent, label, sub = skin
    w, h = 430, 300
    p.setRenderHint(QPainter.Antialiasing)
    p.fillRect(QRectF(0, 0, w, h), QColor(bg))

    # 顶部条
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 46))
    p.drawRect(QRectF(0, 0, w, 42))
    T(p, QRectF(14, 6, 120, 28), "‹ 复习", F(13, True, True), QColor(label),
      Qt.AlignLeft | Qt.AlignVCenter)
    T(p, QRectF(300, 6, 116, 28), "02:55", F(13, True), QColor(label),
      Qt.AlignRight | Qt.AlignVCenter)

    # 题卡
    card = QRectF(14, 52, w - 28, 132)
    rr(p, card, 18, QColor("#FFFDF8"))
    T(p, QRectF(30, 62, 300, 20), "人类能存活下来并站在自然界顶端…", F(12.5, True),
      QColor(label), Qt.AlignLeft | Qt.AlignVCenter)
    soft = QColor(accent); soft.setAlpha(70)
    for i, s in enumerate(("A. 体内天然携带的自私的基因", "B. 工具的制造", "C. 群体的协作")):
        r = QRectF(30, 90 + i * 28, w - 60, 24)
        rr(p, r, 11, QColor(255, 255, 255, 238), border=soft, bw=1.0)
        T(p, QRectF(r.x() + 11, r.y(), r.width() - 22, r.height()), s, F(10.5),
          QColor(label), Qt.AlignLeft | Qt.AlignVCenter)

    # ---- 底部条 ----
    bar = QRectF(14, 206, w - 28, 86)
    rr(p, bar, 24, QColor("#FFFFFF"))

    # 统计（条内左上）
    x = bar.x() + 16
    y0 = bar.y() + 8
    for i, (k, v, vc) in enumerate((("新", "20", QColor(label)),
                                    ("学", "9", QColor("#2F7A4F")),
                                    ("复", "0", QColor(sub)))):
        T(p, QRectF(x, y0, 14, 16), k, F(9.5), QColor(sub), Qt.AlignLeft | Qt.AlignVCenter)
        x += 14
        T(p, QRectF(x, y0 - 1, 24, 18), v, F(11.5, True), vc, Qt.AlignLeft | Qt.AlignVCenter)
        x += 22
        if i < 2:
            T(p, QRectF(x + 3, y0, 8, 16), "·", F(9, True), QColor(sub))
            x += 14

    # 四个按钮（无虚线分隔，只靠留白）
    gap = 5
    top = bar.y() + 30
    ch = 48
    cw = (bar.width() - 12 - gap * 3) / 4
    for i, (name, g, c) in enumerate(RATES):
        cx = bar.x() + 6 + i * (cw + gap)
        cell = QRectF(cx, top, cw, ch)
        sel_i = (i == sel)
        rr(p, cell, 13, c if sel_i else pastel(c))
        col = QColor("#FFFFFF") if sel_i else c.darker(108)
        T(p, QRectF(cell.x(), cell.y() + 6, cell.width(), 22), name, F(15, True, True), col)
        T(p, QRectF(cell.x(), cell.y() + 27, cell.width(), 15), g, F(9.5, True), col)


class Shot(QWidget):
    def __init__(self, skin):
        super().__init__()
        self.skin = skin
        self.setFixedSize(430, 300)

    def paintEvent(self, e):
        p = QPainter(self)
        draw(p, self.skin, 2)


class Overview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 44 + len(SKINS) * 300)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        T(p, QRectF(16, 10, 400, 26), "7 套卡片模板 · 同一套底部（无虚线分隔）",
          F(13, True, True), QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        for i, sk in enumerate(SKINS):
            p.save()
            p.translate(0, 44 + i * 300)
            draw(p, sk, 2)
            p.restore()


for i, sk in enumerate(SKINS):
    w = Shot(sk); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"rv3-{i + 1}.png"))
ov = Overview(); ov.show(); app.processEvents()
ov.grab().save(os.path.join(APP, "shots", "rv3-overview.png"))
print("saved 7 + overview")
