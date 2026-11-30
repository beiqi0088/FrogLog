# -*- coding: utf-8 -*-
"""哥布林怪物效果图：征途页 + 4 个等级形象对比。"""
import os, sys, math
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QPainter, QPen, QFont, QPainterPath, QBrush,
                           QPolygonF, QLinearGradient)
import theme

app = QApplication(sys.argv)
T = theme.theme_tokens("anki-mint")
DEEP, PAPER, PANEL, INK, INK2, INK3, LINE = (
    T["deep"], T["page"], T["panel"], T["ink"], T["ink2"], T["ink3"], T["line"])
FONT = "KaiTi"

# 等级配置：皮肤、帽子、帽带、工具、表情
LEVELS = [
    dict(name="青泡泡", skin="#7FB86F", skin2="#5E9451", hat="#C8A97A", band="#A8Apresent",
         tool="stick", mood="happy", ear="#6AA35C"),
    dict(name="蓝泡泡", skin="#6FA9C9", skin2="#4F8AAE", hat="#3E6FA8", band="#2E5580",
         tool="dagger", mood="grin", ear="#578FAB"),
    dict(name="紫泡泡", skin="#9A7FC4", skin2="#7A5FA8", hat="#6B4EA8", band="#4E3780",
         tool="club", mood="angry", ear="#8168AC"),
    dict(name="金泡泡", skin="#C9A94E", skin2="#A98A32", hat="#C9A227", band="#8E6F14",
         tool="staff", mood="smug", ear="#B08F3A"),
]
LEVELS[0]["band"] = "#A8895E"


def draw_goblin(p: QPainter, rect: QRectF, cfg: dict, scale=1.0):
    """完整哥布林：帽子、尖耳、大鼻子、獠牙、身体、手臂、腿、手持工具。"""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    s = min(w, h) * scale
    cx = x + w / 2
    top = y + h * 0.02
    skin, skin2 = QColor(cfg["skin"]), QColor(cfg["skin2"])
    hat, band = QColor(cfg["hat"]), QColor(cfg["band"])
    outline = QPen(QColor(62, 46, 36), max(1.2, s * 0.008), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    # ---------- 地面阴影 ----------
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 30))
    p.drawEllipse(QRectF(cx - s * 0.26, top + s * 0.90, s * 0.52, s * 0.075))

    # ---------- 腿和脚 ----------
    leg_w, leg_h = s * 0.095, s * 0.16
    for sx in (-1, 1):
        lx = cx + sx * s * 0.105
        p.setPen(outline)
        p.setBrush(skin2)
        p.drawRoundedRect(QRectF(lx - leg_w / 2, top + s * 0.74, leg_w, leg_h), leg_w * 0.4, leg_w * 0.4)
        # 脚
        p.setBrush(QColor("#4A3527"))
        p.drawRoundedRect(QRectF(lx - leg_w * 0.75, top + s * 0.885,
                                 leg_w * 1.5, s * 0.042), s * 0.02, s * 0.02)

    # ---------- 身体 ----------
    body = QPainterPath()
    body.moveTo(cx - s * 0.20, top + s * 0.42)
    body.cubicTo(cx - s * 0.26, top + s * 0.58, cx - s * 0.23, top + s * 0.76,
                 cx - s * 0.15, top + s * 0.79)
    body.lineTo(cx + s * 0.15, top + s * 0.79)
    body.cubicTo(cx + s * 0.23, top + s * 0.76, cx + s * 0.26, top + s * 0.58,
                 cx + s * 0.20, top + s * 0.42)
    body.closeSubpath()
    g = QLinearGradient(0, top + s * 0.4, 0, top + s * 0.8)
    g.setColorAt(0, skin.lighter(110))
    g.setColorAt(1, skin2)
    p.setPen(outline)
    p.setBrush(QBrush(g))
    p.drawPath(body)

    # 肚皮
    belly = QPainterPath()
    belly.moveTo(cx - s * 0.10, top + s * 0.52)
    belly.cubicTo(cx - s * 0.13, top + s * 0.66, cx - s * 0.10, top + s * 0.76,
                  cx, top + s * 0.77)
    belly.cubicTo(cx + s * 0.10, top + s * 0.76, cx + s * 0.13, top + s * 0.66,
                  cx + s * 0.10, top + s * 0.52)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 46))
    p.drawPath(belly)

    # 腰带
    p.setPen(outline)
    p.setBrush(QColor("#5A4030"))
    p.drawRoundedRect(QRectF(cx - s * 0.165, top + s * 0.70, s * 0.33, s * 0.045),
                      s * 0.012, s * 0.012)
    p.setBrush(QColor("#D9A441"))
    p.drawEllipse(QPointF(cx, top + s * 0.723), s * 0.024, s * 0.024)

    # ---------- 手臂 ----------
    arm = QPen(skin.darker(108), max(2.0, s * 0.045), Qt.SolidLine, Qt.RoundCap)
    p.setPen(arm)
    # 左手插腰
    p.drawLine(QPointF(cx - s * 0.19, top + s * 0.48), QPointF(cx - s * 0.30, top + s * 0.60))
    p.drawLine(QPointF(cx - s * 0.30, top + s * 0.60), QPointF(cx - s * 0.20, top + s * 0.71))
    # 右手举工具
    p.drawLine(QPointF(cx + s * 0.19, top + s * 0.48), QPointF(cx + s * 0.31, top + s * 0.40))
    p.drawLine(QPointF(cx + s * 0.31, top + s * 0.40), QPointF(cx + s * 0.33, top + s * 0.30))

    # ---------- 工具 ----------
    tool = cfg["tool"]
    hx, hy = cx + s * 0.33, top + s * 0.30
    if tool == "stick":
        p.setPen(QPen(QColor("#8A6238"), max(2.2, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(hx, hy + s * 0.04), QPointF(hx + s * 0.03, hy - s * 0.26))
        p.setPen(outline)
        p.setBrush(QColor("#A87A46"))
        p.drawEllipse(QPointF(hx + s * 0.03, hy - s * 0.27), s * 0.03, s * 0.03)
        p.setPen(QPen(QColor("#7A5330"), 1.4))
        p.drawLine(QPointF(hx + s * 0.005, hy - s * 0.13), QPointF(hx + s * 0.055, hy - s * 0.15))
    elif tool == "dagger":
        p.setPen(outline)
        p.setBrush(QColor("#C9D4DE"))
        p.drawPolygon(QPolygonF([QPointF(hx - s * 0.028, hy - s * 0.02),
                                 QPointF(hx + s * 0.028, hy - s * 0.02),
                                 QPointF(hx + s * 0.02, hy - s * 0.20),
                                 QPointF(hx - s * 0.02, hy - s * 0.20)]))
        p.setBrush(QColor("#EFF6FB"))
        p.drawPolygon(QPolygonF([QPointF(hx, hy - s * 0.02), QPointF(hx + s * 0.02, hy - s * 0.20),
                                 QPointF(hx + s * 0.004, hy - s * 0.20)]))
        p.setBrush(QColor("#5A4030"))
        p.drawRoundedRect(QRectF(hx - s * 0.045, hy - s * 0.015, s * 0.09, s * 0.028), 2, 2)
        p.setBrush(QColor("#C9A227"))
        p.drawRoundedRect(QRectF(hx - s * 0.05, hy - s * 0.03, s * 0.10, s * 0.014), 2, 2)
    elif tool == "club":
        p.setPen(QPen(QColor("#7A5330"), max(2.4, s * 0.022), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(hx, hy + s * 0.05), QPointF(hx + s * 0.03, hy - s * 0.13))
        p.setPen(outline)
        p.setBrush(QColor("#8A6238"))
        p.drawEllipse(QPointF(hx + s * 0.04, hy - s * 0.20), s * 0.07, s * 0.075)
        p.setPen(QPen(QColor("#B9C4CE"), 1.6))
        for a in (-50, -5, 40):
            ar = math.radians(a)
            p.drawLine(QPointF(hx + s * 0.04 + math.cos(ar) * s * 0.05,
                               hy - s * 0.20 + math.sin(ar) * s * 0.055),
                       QPointF(hx + s * 0.04 + math.cos(ar) * s * 0.09,
                               hy - s * 0.20 + math.sin(ar) * s * 0.095))
    else:  # staff
        p.setPen(QPen(QColor("#6B4A2E"), max(2.4, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(hx, hy + s * 0.08), QPointF(hx + s * 0.03, hy - s * 0.26))
        p.setPen(QPen(QColor("#B8912A"), 1.8))
        p.setBrush(QColor("#F1D98A"))
        p.drawEllipse(QPointF(hx + s * 0.03, hy - s * 0.30), s * 0.055, s * 0.055)
        p.setPen(QPen(QColor(255, 255, 255, 190), 1.4))
        p.drawArc(QRectF(hx + s * 0.03 - s * 0.055, hy - s * 0.30 - s * 0.055,
                         s * 0.11, s * 0.11), 40 * 16, 120 * 16)
        for a in (200, 260, 320):
            ar = math.radians(a)
            p.setPen(QPen(QColor("#D9A441"), 1.2))
            p.drawLine(QPointF(hx + s * 0.03 + math.cos(ar) * s * 0.075,
                               hy - s * 0.30 + math.sin(ar) * s * 0.075),
                       QPointF(hx + s * 0.03 + math.cos(ar) * s * 0.10,
                               hy - s * 0.30 + math.sin(ar) * s * 0.10))

    # ---------- 头 ----------
    head = QRectF(cx - s * 0.21, top + s * 0.13, s * 0.42, s * 0.30)
    p.setPen(outline)
    p.setBrush(skin.lighter(106))
    p.drawEllipse(head)

    # 耳朵（尖）
    for sx in (-1, 1):
        ear = QPolygonF([
            QPointF(cx + sx * s * 0.19, top + s * 0.22),
            QPointF(cx + sx * s * 0.40, top + s * 0.14),
            QPointF(cx + sx * s * 0.22, top + s * 0.31),
        ])
        p.setPen(outline)
        p.setBrush(QColor(cfg["ear"]))
        p.drawPolygon(ear)

    # 眼睛 + 表情
    ey = top + s * 0.255
    for sx in (-1, 1):
        ex = cx + sx * s * 0.085
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFDF8"))
        p.drawEllipse(QPointF(ex, ey), s * 0.052, s * 0.045)
        p.setBrush(QColor("#2B2018"))
        if cfg["mood"] == "angry":
            p.drawEllipse(QPointF(ex, ey + s * 0.006), s * 0.026, s * 0.026)
            p.setPen(QPen(QColor("#2B2018"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(ex - sx * s * 0.05, ey - s * 0.045),
                       QPointF(ex + sx * s * 0.045, ey - s * 0.025))
        elif cfg["mood"] == "smug":
            p.drawArc(QRectF(ex - s * 0.028, ey - s * 0.012, s * 0.056, s * 0.034),
                      200 * 16, 140 * 16)
            p.setPen(QPen(QColor("#2B2018"), max(1.2, s * 0.01)))
            p.drawLine(QPointF(ex - s * 0.05, ey - s * 0.04),
                       QPointF(ex + sx * s * 0.045, ey - s * 0.045))
        else:
            p.drawEllipse(QPointF(ex, ey), s * 0.028, s * 0.030)
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(ex + s * 0.010, ey - s * 0.010), s * 0.010, s * 0.010)

    # 大鼻子
    p.setPen(outline)
    p.setBrush(skin.lighter(112))
    p.drawEllipse(QPointF(cx, top + s * 0.335), s * 0.038, s * 0.030)

    # 嘴 + 獠牙
    mouth = QPainterPath()
    mouth.moveTo(cx - s * 0.09, top + s * 0.375)
    mouth.quadTo(cx, top + s * 0.43, cx + s * 0.09, top + s * 0.375)
    p.setPen(QPen(QColor("#2B2018"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(QColor("#5E2A2A"))
    p.drawPath(mouth)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#FFFDF8"))
    for sx in (-1, 1):
        p.drawPolygon(QPolygonF([
            QPointF(cx + sx * s * 0.055, top + s * 0.385),
            QPointF(cx + sx * s * 0.035, top + s * 0.425),
            QPointF(cx + sx * s * 0.018, top + s * 0.382),
        ]))
    # 舌头
    p.setBrush(QColor("#C4645E"))
    p.drawEllipse(QPointF(cx, top + s * 0.408), s * 0.028, s * 0.015)

    # ---------- 帽子（尖顶巫师帽） ----------
    base_y = top + s * 0.165
    # 帽檐
    p.setPen(outline)
    p.setBrush(hat.darker(112))
    p.drawEllipse(QRectF(cx - s * 0.245, base_y - s * 0.026, s * 0.49, s * 0.062))
    # 帽身：左宽右尖，顶端向右折
    cone = QPainterPath()
    cone.moveTo(cx - s * 0.155, base_y + s * 0.004)
    cone.cubicTo(cx - s * 0.13, base_y - s * 0.10,
                 cx - s * 0.055, base_y - s * 0.19,
                 cx + s * 0.035, base_y - s * 0.255)
    cone.cubicTo(cx + s * 0.075, base_y - s * 0.275,
                 cx + s * 0.115, base_y - s * 0.268,
                 cx + s * 0.145, base_y - s * 0.245)
    cone.cubicTo(cx + s * 0.10, base_y - s * 0.235,
                 cx + s * 0.075, base_y - s * 0.215,
                 cx + s * 0.065, base_y - s * 0.185)
    cone.cubicTo(cx + s * 0.09, base_y - s * 0.11,
                 cx + s * 0.14, base_y - s * 0.05,
                 cx + s * 0.155, base_y + s * 0.004)
    cone.closeSubpath()
    hg = QLinearGradient(0, base_y - s * 0.27, 0, base_y)
    hg.setColorAt(0, hat.lighter(118))
    hg.setColorAt(1, hat)
    p.setBrush(QBrush(hg))
    p.drawPath(cone)
    # 帽带
    p.setPen(outline)
    p.setBrush(band)
    p.drawRoundedRect(QRectF(cx - s * 0.163, base_y - s * 0.052, s * 0.326, s * 0.058),
                      s * 0.018, s * 0.018)
    # 帽扣
    p.setBrush(QColor("#F1D98A"))
    p.drawRoundedRect(QRectF(cx + s * 0.045, base_y - s * 0.048, s * 0.038, s * 0.046), 2, 2)
    # 补丁（低等级才有）
    if cfg["name"] in ("青泡泡", "蓝泡泡"):
        p.setPen(QPen(QColor(62, 46, 36), 1.2))
        p.setBrush(QColor(255, 255, 255, 70))
        p.drawRoundedRect(QRectF(cx - s * 0.10, base_y - s * 0.15, s * 0.055, s * 0.05), 2, 2)
        p.setPen(QPen(QColor(62, 46, 36), 1.0))
        p.drawLine(QPointF(cx - s * 0.09, base_y - s * 0.14),
                   QPointF(cx - s * 0.06, base_y - s * 0.11))

    p.restore()


class Goblin(QWidget):
    def __init__(self, cfg, size=150, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setFixedSize(size, int(size * 1.05))

    def paintEvent(self, e):
        p = QPainter(self)
        draw_goblin(p, QRectF(0, 0, self.width(), self.height()), self.cfg)


class RoundCard(QWidget):
    def __init__(self, bg=PANEL, parent=None):
        super().__init__(parent)
        self.bg = bg

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(QPen(QColor(INK), 1.2))
        p.setBrush(QColor(self.bg))
        p.drawRoundedRect(r, 16, 16)


def label(text, size=12, color=INK, weight=600):
    lab = QLabel(text)
    lab.setStyleSheet(
        f"background:transparent;color:{color};font-family:'{FONT}';"
        f"font-size:{size}px;font-weight:{weight};")
    return lab


def chip(text, bg, fg="#FFFDF8", size=10):
    lab = QLabel(text)
    lab.setStyleSheet(f"background:{bg};color:{fg};border-radius:9px;"
                      f"font-size:{size}px;font-weight:700;padding:2px 9px;")
    return lab


class PlanMock(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setStyleSheet(f"QWidget#root{{background:{PAPER};}}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        band = QWidget()
        band.setFixedHeight(86)
        band.setStyleSheet(f"background:{DEEP};")
        bl = QHBoxLayout(band)
        bl.setContentsMargins(18, 8, 18, 8)
        bl.addWidget(label("征途", 26, "#FFFDF8", 700))
        bl.addStretch(1)
        sw = QLabel("")
        sw.setFixedSize(56, 30)
        sw.setStyleSheet("background:#FFF3D6;border-radius:15px;")
        bl.addWidget(sw)
        root.addWidget(band)

        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(16, 12, 16, 10)
        pl.setSpacing(12)

        # 今日任务（不再有今日已吃）
        task = RoundCard()
        task.setFixedHeight(150)
        tl = QVBoxLayout(task)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(2)
        head = QHBoxLayout()
        head.addWidget(label("今日任务", 15, INK, 700))
        head.addStretch(1)
        head.addWidget(chip("重置", "#EAF1E9", INK2, 10))
        tl.addLayout(head)
        time_lb = label("06:00", 40, DEEP, 700)
        time_lb.setAlignment(Qt.AlignCenter)
        tl.addWidget(time_lb)
        hint = label("已暂停 · 回到学习页继续计时", 11, INK2, 400)
        hint.setAlignment(Qt.AlignCenter)
        tl.addWidget(hint)
        pl.addWidget(task)

        # 哥布林卡（今日已吃移到卡里）
        card = RoundCard()
        card.setFixedHeight(392)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 12, 16, 12)
        cl.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(label("青泡泡", 18, INK, 700))
        top.addWidget(chip("Lv.1", "#7FB86F"))
        top.addStretch(1)
        top.addWidget(label("吃蛙记录 ›", 11, INK3, 400))
        top.addWidget(chip("等级 ›", T["brand_soft"], DEEP, 11))
        cl.addLayout(top)

        # 今日已吃 + 哥布林
        mid = QHBoxLayout()
        mid.setSpacing(6)
        eaten_box = QWidget()
        eb = QVBoxLayout(eaten_box)
        eb.setContentsMargins(0, 6, 0, 0)
        eb.setSpacing(0)
        eb.addWidget(label("今日已吃", 10.5, INK3, 400))
        num = label("0", 26, DEEP, 700)
        eb.addWidget(num)
        eb.addWidget(label("只", 10, INK3, 400))
        eb.addStretch(1)
        mid.addWidget(eaten_box, 0, Qt.AlignTop)
        g = Goblin(LEVELS[0], 186)
        mid.addWidget(g, 1, Qt.AlignHCenter)
        cl.addLayout(mid)

        # 进度
        bar = QWidget()
        bar.setFixedHeight(8)
        bar.setStyleSheet(f"background:{LINE};border-radius:4px;")
        bl2 = QHBoxLayout(bar)
        bl2.setContentsMargins(0, 0, 0, 0)
        fill = QWidget()
        fill.setStyleSheet("background:#C4562E;border-radius:4px;")
        fill.setFixedWidth(150)
        bl2.addWidget(fill)
        bl2.addStretch(1)
        cl.addWidget(bar)
        h = label("已吃 2 / 3 只 · 再吃 1 只升级为「蓝泡泡」", 10.5, INK2, 400)
        h.setAlignment(Qt.AlignCenter)
        cl.addWidget(h)

        stats = QHBoxLayout()
        for k, v in (("已吃青蛙", "2 只"), ("累计学习", "90 分钟"), ("下一级", "1 只")):
            box = QWidget()
            bx = QVBoxLayout(box)
            bx.setContentsMargins(0, 0, 0, 0)
            bx.setSpacing(0)
            bx.addWidget(label(v, 16, INK, 700))
            bx.addWidget(label(k, 9.5, INK3, 400))
            stats.addWidget(box, 1)
        cl.addLayout(stats)
        pl.addWidget(card)
        pl.addStretch(1)
        root.addWidget(page, 1)


class LevelsMock(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("lv")
        self.setStyleSheet(f"QWidget#lv{{background:{PAPER};}}")
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 16)
        root.setSpacing(10)
        root.addWidget(label("哥布林等级形态（帽子 / 皮肤 / 工具 / 表情都会变）", 13, INK, 700))
        row = QHBoxLayout()
        row.setSpacing(10)
        for i, cfg in enumerate(LEVELS):
            box = RoundCard()
            bx = QVBoxLayout(box)
            bx.setContentsMargins(6, 8, 6, 8)
            bx.setSpacing(2)
            nm = label(cfg["name"], 12, INK, 700)
            nm.setAlignment(Qt.AlignCenter)
            bx.addWidget(nm)
            bx.addWidget(label(f"Lv.{i + 1}", 10, INK3, 400), 0, Qt.AlignHCenter)
            bx.addWidget(Goblin(cfg, 92), 0, Qt.AlignHCenter)
            row.addWidget(box, 1)
        root.addLayout(row)
        root.addWidget(label("升级后：帽色/帽带、皮肤色、耳朵、表情、手持工具（木棍→匕首→狼牙棒→法杖）逐级变化", 10.5, INK2, 400))
        root.addStretch(1)


a = PlanMock(); a.resize(430, 880); a.show()
app.processEvents()
a.grab().save(os.path.join(APP, "shots", "goblin-plan.png"))
b = LevelsMock(); b.resize(430, 300); b.show()
app.processEvents()
b.grab().save(os.path.join(APP, "shots", "goblin-levels.png"))
print("saved both")
