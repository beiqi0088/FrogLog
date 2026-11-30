# -*- coding: utf-8 -*-
"""卡片模板 × 复习底部（统计 + 四个评分按钮）大改版效果图。

每张图 = 一套卡片模板：皮肤底色 + 题卡缩略 + 新的紧凑评分条。
"""
import os, sys, math
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QLinearGradient

app = QApplication(sys.argv)
import theme

RATES = [("重来", "1 分钟"), ("困难", "6 分钟"), ("记住", "11 分钟"), ("轻松", "4 天")]


def font(size, bold=False, kai=False):
    f = QFont("KaiTi" if kai else theme.FONT)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


def text(p, rect, s, f, color, align=Qt.AlignCenter):
    p.setFont(f)
    p.setPen(color)
    p.drawText(rect, align, s)


def shade(c: QColor, f: float) -> QColor:
    """f>1 提亮，f<1 压暗。"""
    if f >= 1:
        return c.lighter(int(f * 100))
    return c.darker(int(100 / max(0.05, f)))


def rrect(p, r, rad, fill, border=None, bw=1.0):
    p.setPen(QPen(border, bw) if border else Qt.NoPen)
    p.setBrush(fill if isinstance(fill, QBrush) else QColor(fill))
    p.drawRoundedRect(r, rad, rad)


# ---- 每套模板的评分条样式 ----
STYLES = {
    "sky": dict(name="天蓝薰衣", bg="#B3E5FC", accent="#E91E63", bar="#FFFFFF",
                label="#263238", sub="#5C7A8A", sep="line", icons=False, radius=18),
    "glass": dict(name="弥散雾影", bg="#F0EEF8", accent="#5C6BC0", bar="#FFFFFF",
                  label="#333333", sub="#7A7794", sep="none", icons=False, radius=20),
    "sunset": dict(name="淡粉紫橙", bg="#FFE5F1", accent="#E65100", bar="#FFF7EC",
                   label="#263238", sub="#9A6A55", sep="line", icons=False, radius=18),
    "candy": dict(name="粉彩撞色", bg="#FFF0F8", accent="#FF69B4", bar="#FFFFFF",
                  label="#8A0051", sub="#B06A93", sep="dot", icons=False, radius=16),
    "lime": dict(name="绿韵黄调", bg="#D1F2EB", accent="#43A047", bar="#FBFDEB",
                 label="#263238", sub="#6E8A6A", sep="line", icons=False, radius=18),
    "bean": dict(name="豆沙绿语", bg="#C7EDCC", accent="#4F8F9D", bar="#F4FBF4",
                 label="#2D4B4B", sub="#5F7C74", sep="dash", icons=False, radius=16),
    "mint": dict(name="青柠薄荷", bg="#C7ECEE", accent="#079992", bar="#FFFFFF",
                 label="#263238", sub="#4E8A8A", sep="none", icons=True, radius=20),
}

BAR_H = 62           # 新的按钮高度：明显比原来矮
CELL_GAP = 6


def draw_page(p: QPainter, st: dict, highlights=None):
    w, h = 430, 300
    p.setRenderHint(QPainter.Antialiasing)
    bg = QColor(st["bg"])
    p.fillRect(QRectF(0, 0, w, h), bg)
    # 顶部标题（模拟复习页色带下沿）
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 40))
    p.drawRect(QRectF(0, 0, w, 44))
    text(p, QRectF(14, 8, 120, 28), "‹ 复习", font(13, True, True), QColor(st["label"]),
         Qt.AlignLeft | Qt.AlignVCenter)
    text(p, QRectF(300, 8, 116, 28), "02:55", font(13, True), QColor(st["label"]),
         Qt.AlignRight | Qt.AlignVCenter)

    # 题卡缩略
    card = QRectF(14, 56, w - 28, 128)
    rr = rrect(p, card, st["radius"], QColor(255, 255, 255, 235))
    text(p, QRectF(30, 68, 200, 22), "人类能存活下来并站在自然界顶端…", font(12.5, True),
         QColor(st["label"]), Qt.AlignLeft | Qt.AlignVCenter)
    for i, s in enumerate(("A. 体内天然携带的自私的基因", "B. 工具的制造", "C. 群体的协作")):
        r = QRectF(30, 98 + i * 27, w - 60, 23)
        soft = QColor(st["accent"]); soft.setAlpha(90)
        rrect(p, r, 10, QColor(255, 255, 255, 232), border=soft, bw=1.0)
        text(p, QRectF(r.x() + 10, r.y(), r.width() - 20, r.height()), s,
             font(10.5), QColor(st["label"]), Qt.AlignLeft | Qt.AlignVCenter)

    # ---- 底部：统计 + 四个矮按钮 ----
    bar = QRectF(14, 208, w - 28, 84)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 16))
    p.drawRoundedRect(bar.translated(0, 2), st["radius"], st["radius"])
    rrect(p, bar, st["radius"], QColor(st["bar"]))

    # 统计行：条内左上，紧凑
    stats = [("新", "20"), ("学", "9"), ("复", "0")]
    x = bar.x() + 12
    for i, (k, v) in enumerate(stats):
        text(p, QRectF(x, bar.y() + 7, 14, 16), k, font(9.5, False), QColor(st["sub"]),
             Qt.AlignLeft | Qt.AlignVCenter)
        x += 14
        text(p, QRectF(x, bar.y() + 6, 22, 18), v, font(11, True), QColor(st["label"]),
             Qt.AlignLeft | Qt.AlignVCenter)
        x += 21
        if i < 2:
            text(p, QRectF(x + 2, bar.y() + 7, 8, 16), "·", font(9, True), QColor(st["sub"]))
            x += 13

    # 按钮区：矮而宽
    top = bar.y() + 28
    cell_h = bar.height() - 36
    cell_w = (bar.width() - 8 - CELL_GAP * 3) / 4
    rate_cols = [QColor("#C4562E"), QColor("#A9761C"), QColor("#2F7A4F"), QColor("#0F7C86")]
    for i, (name, gap) in enumerate(RATES):
        cx = bar.x() + 4 + i * (cell_w + CELL_GAP)
        cell = QRectF(cx, top, cell_w, cell_h)
        base = rate_cols[i]
        pastel = QColor(base)
        pastel.setHsv(pastel.hue(), max(18, int(pastel.saturation() * 0.42)), 250)
        if i == 2:
            pastel = pastel.darker(103)
        sel = bool(highlights and i in highlights)
        rrect(p, cell, 12, QColor(base) if sel else pastel)
        col = QColor("#FFFFFF") if sel else shade(base, 0.78)
        if st["icons"]:
            # 小圆点代替图标（避免字体缺字）
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(QPointF(cell.x() + 15, cell.y() + 16), 3.2, 3.2)
            text(p, QRectF(cell.x() + 22, cell.y() + 5, cell.width() - 22, 20), name,
                 font(12.5, True, True), col)
            text(p, QRectF(cell.x(), cell.y() + 25, cell.width(), 12), gap, font(8.5), col)
        else:
            text(p, QRectF(cell.x(), cell.y() + 6, cell.width(), 20), name,
                 font(14, True, True), col)
            text(p, QRectF(cell.x(), cell.y() + 26, cell.width(), 14), gap, font(9), col)
        if st["sep"] != "none" and i < 3:
            sx = cx + cell_w + CELL_GAP / 2
            style = {"line": Qt.SolidLine, "dot": Qt.DotLine, "dash": Qt.DashLine}[st["sep"]]
            p.setPen(QPen(QColor(st["sub"]), 0.9, style))
            p.drawLine(QPointF(sx, cell.y() + 6), QPointF(sx, cell.bottom() - 6))


class Shot(QWidget):
    def __init__(self, st, highlights=None):
        super().__init__()
        self.st = st
        self.highlights = highlights or []
        self.setFixedSize(430, 300)

    def paintEvent(self, e):
        p = QPainter(self)
        draw_page(p, self.st, self.highlights)


for key, st in STYLES.items():
    hl = {2} if key == "candy" else set()
    w = Shot(st, hl); w.show(); app.processEvents()
    w.grab().save(os.path.join(APP, "shots", f"tpl-{key}.png"))
print("saved", len(STYLES))



class Overview(QWidget):
    """7 套模板的底部条总览。"""

    def __init__(self):
        super().__init__()
        self.setFixedSize(430, 40 + len(STYLES) * 100)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F6F3"))
        text(p, QRectF(16, 8, 400, 24),
             "7 套卡片模板 · 复习底部（统计 + 四个矮评分按钮）",
             font(13, True, True), QColor("#26211A"), Qt.AlignLeft | Qt.AlignVCenter)
        y = 40
        for key, st in STYLES.items():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(st["bg"]))
            p.drawRoundedRect(QRectF(14, y, 402, 88), 14, 14)
            text(p, QRectF(24, y + 2, 220, 16), st["name"], font(9.5, True),
                 QColor(st["label"]), Qt.AlignLeft | Qt.AlignVCenter)
            p.save()
            p.translate(14, y + 18)
            p.scale(0.92, 0.92)
            p.translate(-14, -208)
            draw_page_bar_only(p, st)
            p.restore()
            y += 100


def draw_page_bar_only(p, st):
    """只画底部评分条（总览用）。"""
    bar = QRectF(14, 208, 402, 84)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 16))
    p.drawRoundedRect(bar.translated(0, 2), st["radius"], st["radius"])
    rrect(p, bar, st["radius"], QColor(st["bar"]))
    stats = [("新", "20"), ("学", "9"), ("复", "0")]
    x = bar.x() + 12
    for i, (k, v) in enumerate(stats):
        text(p, QRectF(x, bar.y() + 7, 14, 16), k, font(9.5), QColor(st["sub"]),
             Qt.AlignLeft | Qt.AlignVCenter)
        x += 14
        text(p, QRectF(x, bar.y() + 6, 22, 18), v, font(11, True), QColor(st["label"]),
             Qt.AlignLeft | Qt.AlignVCenter)
        x += 21
        if i < 2:
            text(p, QRectF(x + 2, bar.y() + 7, 8, 16), "·", font(9, True), QColor(st["sub"]))
            x += 13
    top = bar.y() + 28
    cell_h = bar.height() - 36
    cell_w = (bar.width() - 8 - CELL_GAP * 3) / 4
    rate_cols = [QColor("#C4562E"), QColor("#A9761C"), QColor("#2F7A4F"), QColor("#0F7C86")]
    for i, (name, gap) in enumerate(RATES):
        cx = bar.x() + 4 + i * (cell_w + CELL_GAP)
        cell = QRectF(cx, top, cell_w, cell_h)
        base = rate_cols[i]
        pastel = QColor(base)
        pastel.setHsv(pastel.hue(), max(18, int(pastel.saturation() * 0.42)), 250)
        rrect(p, cell, 12, pastel)
        col = shade(base, 0.78)
        if st["icons"]:
            p.setPen(Qt.NoPen); p.setBrush(col)
            p.drawEllipse(QPointF(cell.x() + 15, cell.y() + 16), 3.2, 3.2)
            text(p, QRectF(cell.x() + 22, cell.y() + 5, cell.width() - 22, 20), name,
                 font(12.5, True, True), col)
            text(p, QRectF(cell.x(), cell.y() + 25, cell.width(), 12), gap, font(8.5), col)
        else:
            text(p, QRectF(cell.x(), cell.y() + 6, cell.width(), 20), name,
                 font(14, True, True), col)
            text(p, QRectF(cell.x(), cell.y() + 26, cell.width(), 14), gap, font(9), col)
        if st["sep"] != "none" and i < 3:
            sx = cx + cell_w + CELL_GAP / 2
            style = {"line": Qt.SolidLine, "dot": Qt.DotLine, "dash": Qt.DashLine}[st["sep"]]
            p.setPen(QPen(QColor(st["sub"]), 0.9, style))
            p.drawLine(QPointF(sx, cell.y() + 6), QPointF(sx, cell.bottom() - 6))


ov = Overview(); ov.show(); app.processEvents()
ov.grab().save(os.path.join(APP, "shots", "tpl-overview.png"))
print("overview saved")
