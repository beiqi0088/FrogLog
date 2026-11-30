# -*- coding: utf-8 -*-
"""史莱姆怪物效果图：征途页 + 四级形态对比。"""
import os, sys, math
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QPainter, QPen, QFont, QPainterPath, QBrush,
                           QPolygonF, QLinearGradient, QRadialGradient)
import theme

app = QApplication(sys.argv)
T = theme.theme_tokens("anki-mint")
DEEP, PAPER, PANEL, INK, INK2, INK3, LINE = (
    T["deep"], T["page"], T["panel"], T["ink"], T["ink2"], T["ink3"], T["line"])
FONT = "KaiTi"
OUT = QColor(46, 56, 48)

LEVELS = [
    dict(name="青史莱姆", body="#7FD1A2", deep="#3E9C6B", light="#D6F7E4",
         acc="sprout", mood="calm", crown=None),
    dict(name="蓝史莱姆", body="#7FB6E8", deep="#3F74B8", light="#DCEEFF",
         acc="sword", mood="happy", crown=None),
    dict(name="紫史莱姆", body="#B393E0", deep="#6E4FA8", light="#EFE3FF",
         acc="helmet", mood="smug", crown=None),
    dict(name="金史莱姆", body="#F0CE72", deep="#B08A22", light="#FFF4CC",
         acc="staff", mood="proud", crown="gold"),
]


def draw_slime(p: QPainter, rect: QRectF, cfg: dict):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    s = min(w, h)
    cx = x + w / 2
    base = y + h * 0.86
    top = y + h * 0.21
    body = QColor(cfg["body"])
    deep = QColor(cfg["deep"])
    light = QColor(cfg["light"])

    # 地面水渍
    p.setPen(Qt.NoPen)
    pud = QRadialGradient(QPointF(cx, base + s * 0.03), s * 0.30)
    pc = QColor(deep)
    pc.setAlpha(70)
    pud.setColorAt(0, pc)
    pud.setColorAt(1, QColor(0, 0, 0, 0))
    p.setBrush(QBrush(pud))
    p.drawEllipse(QRectF(cx - s * 0.33, base - s * 0.02, s * 0.66, s * 0.11))

    # 身体：上尖下圆的果冻形，左右轻微不对称
    bodyp = QPainterPath()
    tipx = cx + s * 0.015
    # 圆润的果冻形：矮一点的圆顶 + 略尖的顶心 + 摊开的底部
    bodyp.moveTo(tipx, top)
    bodyp.cubicTo(cx + s * 0.13, top + s * 0.03, cx + s * 0.265, top + s * 0.16,
                  cx + s * 0.275, base - s * 0.10)
    bodyp.cubicTo(cx + s * 0.278, base - s * 0.012, cx + s * 0.15, base + s * 0.016,
                  cx, base + s * 0.016)
    bodyp.cubicTo(cx - s * 0.15, base + s * 0.016, cx - s * 0.278, base - s * 0.012,
                  cx - s * 0.275, base - s * 0.10)
    bodyp.cubicTo(cx - s * 0.265, top + s * 0.16, cx - s * 0.13, top + s * 0.03,
                  tipx, top)
    bodyp.closeSubpath()

    bg = QLinearGradient(0, top, 0, base)
    c1 = QColor(body); c1.setAlpha(228)
    c2 = QColor(deep); c2.setAlpha(240)
    bg.setColorAt(0, c1)
    bg.setColorAt(0.62, c1)
    bg.setColorAt(1, c2)
    p.setPen(QPen(QColor(deep.darker(150)), max(1.2, s * 0.0120), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QBrush(bg))
    p.drawPath(bodyp)

    # 内部高光团（果冻透光感）
    p.save()
    p.setClipPath(bodyp)
    ig = QRadialGradient(QPointF(cx - s * 0.06, base - s * 0.16), s * 0.24)
    wc = QColor(light); wc.setAlpha(150)
    ig.setColorAt(0, wc)
    ig.setColorAt(1, QColor(255, 255, 255, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(ig))
    p.drawEllipse(QRectF(cx - s * 0.30, base - s * 0.40, s * 0.60, s * 0.42))

    # 内部小气泡
    bc = QColor(255, 255, 255, 90)
    p.setBrush(bc)
    for dx, dy, r in ((0.10, 0.40, 0.020), (-0.09, 0.52, 0.014), (0.03, 0.62, 0.011),
                      (-0.14, 0.36, 0.009), (0.15, 0.55, 0.008)):
        p.drawEllipse(QPointF(cx + dx * s, top + dy * s), r * s, r * s)

    # 底部内阴影（更立体）
    sg = QLinearGradient(0, base - s * 0.10, 0, base)
    sg.setColorAt(0, QColor(0, 0, 0, 0))
    sg.setColorAt(1, QColor(0, 0, 0, 40))
    p.setBrush(QBrush(sg))
    p.drawRect(QRectF(cx - s * 0.30, base - s * 0.10, s * 0.60, s * 0.12))
    p.restore()

    # 大高光（左上）+ 小反光点
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 150))
    p.drawEllipse(QRectF(cx - s * 0.185, top + s * 0.115, s * 0.115, s * 0.075))
    p.setBrush(QColor(255, 255, 255, 220))
    p.drawEllipse(QPointF(cx - s * 0.155, top + s * 0.135), s * 0.019, s * 0.014)
    # 右侧弱高光
    p.setBrush(QColor(255, 255, 255, 80))
    p.drawEllipse(QRectF(cx + s * 0.10, top + s * 0.30, s * 0.055, s * 0.11))

    # 边缘光（右下）
    p.setPen(QPen(QColor(255, 255, 255, 120), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(cx - s * 0.20, base - s * 0.30, s * 0.40, s * 0.30), 300 * 16, 90 * 16)

    # ---------- 表情（每个等级都不一样） ----------
    ey = top + s * 0.36
    mood = cfg["mood"]

    def blush(alpha=62):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 150, 150, alpha))
        for sx in (-1, 1):
            p.drawEllipse(QPointF(cx + sx * s * 0.135, ey + s * 0.045), s * 0.030, s * 0.017)

    if mood == "calm":
        # Lv1：呆萌圆眼 + 小圆嘴
        blush(50)
        for sx in (-1, 1):
            ex = cx + sx * s * 0.078
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FBFDFB"))
            p.drawEllipse(QPointF(ex, ey), s * 0.042, s * 0.048)
            p.setBrush(QColor("#22312A"))
            p.drawEllipse(QPointF(ex, ey + s * 0.004), s * 0.026, s * 0.032)
            p.setBrush(QColor(255, 255, 255, 240))
            p.drawEllipse(QPointF(ex + s * 0.010, ey - s * 0.014), s * 0.010, s * 0.011)
            p.setBrush(QColor(255, 255, 255, 150))
            p.drawEllipse(QPointF(ex - s * 0.008, ey + s * 0.016), s * 0.005, s * 0.005)
        p.setPen(QPen(QColor("#2A3A31"), max(1.3, s * 0.011)))
        p.setBrush(QColor("#3A4A40"))
        p.drawEllipse(QPointF(cx, ey + s * 0.075), s * 0.017, s * 0.021)

    elif mood == "happy":
        # Lv2：弯弯笑眼 + 张嘴大笑 + 小舌头
        blush(78)
        for sx in (-1, 1):
            ex = cx + sx * s * 0.080
            p.setPen(QPen(QColor("#22312A"), max(1.8, s * 0.015), Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(ex - s * 0.042, ey - s * 0.020, s * 0.084, s * 0.052),
                      20 * 16, 140 * 16)
        mouth = QPainterPath()
        mouth.moveTo(cx - s * 0.052, ey + s * 0.050)
        mouth.quadTo(cx, ey + s * 0.115, cx + s * 0.052, ey + s * 0.050)
        mouth.quadTo(cx, ey + s * 0.070, cx - s * 0.052, ey + s * 0.050)
        p.setPen(QPen(QColor("#22312A"), max(1.2, s * 0.010)))
        p.setBrush(QColor("#4A2A2C"))
        p.drawPath(mouth)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#E98C8C"))
        p.drawEllipse(QPointF(cx, ey + s * 0.085), s * 0.020, s * 0.010)

    elif mood == "smug":
        # Lv3：半眯眼 + 挑眉 + 斜嘴坏笑
        blush(58)
        for sx in (-1, 1):
            ex = cx + sx * s * 0.080
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FBFDFB"))
            p.drawEllipse(QRectF(ex - s * 0.040, ey - s * 0.032, s * 0.080, s * 0.056))
            p.setBrush(QColor("#22312A"))
            p.drawEllipse(QPointF(ex + sx * s * 0.004, ey + s * 0.002), s * 0.022, s * 0.026)
            # 上眼皮压住一半（裁剪在眼白里，避免出现色块边）
            eye_path = QPainterPath()
            eye_path.addEllipse(QRectF(ex - s * 0.040, ey - s * 0.032, s * 0.080, s * 0.056))
            p.save()
            p.setClipPath(eye_path)
            p.setBrush(QColor(cfg["body"]))
            p.drawRect(QRectF(ex - s * 0.046, ey - s * 0.056, s * 0.092, s * 0.042))
            p.restore()
            p.setPen(QPen(QColor("#22312A"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(ex - s * 0.040, ey - s * 0.014), QPointF(ex + s * 0.040, ey - s * 0.012))
            p.setPen(QPen(QColor("#22312A"), max(1.6, s * 0.013), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(ex - sx * s * 0.044, ey - s * 0.060),
                       QPointF(ex + sx * s * 0.030, ey - s * 0.048))
        p.setPen(QPen(QColor("#22312A"), max(1.5, s * 0.012), Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - s * 0.030, ey + s * 0.052, s * 0.078, s * 0.046), 200 * 16, 110 * 16)

    else:  # proud
        # Lv4：星星眼 + 大笑 + 小尖牙
        blush(86)
        for sx in (-1, 1):
            ex = cx + sx * s * 0.080
            star = QPolygonF()
            ro, ri = s * 0.046, s * 0.020
            for k in range(8):
                a = math.radians(-90 + k * 45)
                rr = ro if k % 2 == 0 else ri
                star.append(QPointF(ex + rr * math.cos(a), ey + rr * math.sin(a)))
            p.setPen(QPen(QColor("#8A6B14"), max(1.0, s * 0.008)))
            p.setBrush(QColor("#FFE9A0"))
            p.drawPolygon(star)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 230))
            p.drawEllipse(QPointF(ex - s * 0.008, ey - s * 0.012), s * 0.007, s * 0.007)
        mouth = QPainterPath()
        mouth.moveTo(cx - s * 0.060, ey + s * 0.048)
        mouth.quadTo(cx, ey + s * 0.130, cx + s * 0.060, ey + s * 0.048)
        mouth.quadTo(cx, ey + s * 0.062, cx - s * 0.060, ey + s * 0.048)
        p.setPen(QPen(QColor("#22312A"), max(1.2, s * 0.010)))
        p.setBrush(QColor("#4A2A2C"))
        p.drawPath(mouth)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FBFDFB"))
        p.drawPolygon(QPolygonF([QPointF(cx - s * 0.030, ey + s * 0.052),
                                 QPointF(cx - s * 0.018, ey + s * 0.084),
                                 QPointF(cx - s * 0.008, ey + s * 0.054)]))
        p.drawPolygon(QPolygonF([QPointF(cx + s * 0.030, ey + s * 0.052),
                                 QPointF(cx + s * 0.018, ey + s * 0.084),
                                 QPointF(cx + s * 0.008, ey + s * 0.054)]))
        p.setBrush(QColor("#E98C8C"))
        p.drawEllipse(QPointF(cx, ey + s * 0.100), s * 0.018, s * 0.009)

    # ---------- 头顶配件 ----------
    acc = cfg["acc"]
    if acc == "sprout":
        p.setPen(QPen(QColor("#3E7A4E"), max(1.6, s * 0.014), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(tipx, top + s * 0.005), QPointF(tipx + s * 0.012, top - s * 0.035))
        p.setPen(QPen(QColor(46, 90, 56), max(1.0, s * 0.008)))
        p.setBrush(QColor("#7FBF6A"))
        leaf = QPainterPath()
        leaf.moveTo(tipx + s * 0.010, top - s * 0.035)
        leaf.cubicTo(tipx + s * 0.055, top - s * 0.060, tipx + s * 0.075, top - s * 0.030,
                     tipx + s * 0.030, top - s * 0.018)
        leaf.closeSubpath()
        p.drawPath(leaf)
        leaf2 = QPainterPath()
        leaf2.moveTo(tipx + s * 0.008, top - s * 0.032)
        leaf2.cubicTo(tipx - s * 0.045, top - s * 0.058, tipx - s * 0.068, top - s * 0.028,
                      tipx - s * 0.022, top - s * 0.016)
        leaf2.closeSubpath()
        p.drawPath(leaf2)
    elif acc == "sword":
        # 头顶插一把小木剑
        p.setPen(QPen(QColor(46, 56, 48), max(1.0, s * 0.008)))
        p.setBrush(QColor("#C9A87A"))
        p.drawRoundedRect(QRectF(tipx + s * 0.045, top - s * 0.075, s * 0.022, s * 0.105), 2, 2)
        p.setBrush(QColor("#8A6238"))
        p.drawRoundedRect(QRectF(tipx + s * 0.032, top - s * 0.020, s * 0.048, s * 0.016), 2, 2)
        p.setBrush(QColor("#D9A441"))
        p.drawEllipse(QPointF(tipx + s * 0.056, top - s * 0.082), s * 0.012, s * 0.012)
    elif acc == "helmet":
        # 小铁盔
        p.setPen(QPen(QColor(46, 56, 48), max(1.1, s * 0.009)))
        hg = QLinearGradient(0, top - s * 0.06, 0, top + s * 0.03)
        hg.setColorAt(0, QColor("#D6DEE4"))
        hg.setColorAt(1, QColor("#8E9AA2"))
        p.setBrush(QBrush(hg))
        helm = QPainterPath()
        helm.moveTo(tipx - s * 0.085, top + s * 0.020)
        helm.cubicTo(tipx - s * 0.080, top - s * 0.065, tipx + s * 0.080, top - s * 0.065,
                     tipx + s * 0.085, top + s * 0.020)
        helm.closeSubpath()
        p.drawPath(helm)
        p.setBrush(QColor("#C9637E"))
        p.drawEllipse(QPointF(tipx, top - s * 0.048), s * 0.014, s * 0.014)
    elif acc == "staff":
        p.setPen(QPen(QColor("#8A6238"), max(2.0, s * 0.018), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(tipx + s * 0.02, top + s * 0.02), QPointF(tipx + s * 0.06, top - s * 0.105))
        p.setPen(QPen(QColor(46, 56, 48), max(1.0, s * 0.008)))
        p.setBrush(QColor("#F1D98A"))
        p.drawPolygon(QPolygonF([
            QPointF(tipx + s * 0.060, top - s * 0.105),
            QPointF(tipx + s * 0.090, top - s * 0.135),
            QPointF(tipx + s * 0.080, top - s * 0.175),
            QPointF(tipx + s * 0.045, top - s * 0.160),
            QPointF(tipx + s * 0.032, top - s * 0.125)]))
        p.setPen(QPen(QColor(255, 255, 255, 200), 1.1))
        p.drawLine(QPointF(tipx + s * 0.050, top - s * 0.128),
                   QPointF(tipx + s * 0.070, top - s * 0.163))

    # 王冠（最高级）
    if cfg.get("crown") == "gold":
        p.setPen(QPen(QColor(140, 110, 30), max(1.0, s * 0.008)))
        p.setBrush(QColor("#F5D97A"))
        cw = s * 0.11
        crown = QPolygonF([
            QPointF(tipx - cw / 2, top - s * 0.008),
            QPointF(tipx - cw / 2, top - s * 0.055),
            QPointF(tipx - cw / 4, top - s * 0.022),
            QPointF(tipx, top - s * 0.062),
            QPointF(tipx + cw / 4, top - s * 0.022),
            QPointF(tipx + cw / 2, top - s * 0.055),
            QPointF(tipx + cw / 2, top - s * 0.008)])
        p.drawPolygon(crown)
        p.setBrush(QColor("#E2725B"))
        p.drawEllipse(QPointF(tipx, top - s * 0.030), s * 0.010, s * 0.010)
        # 小闪光
        p.setPen(QPen(QColor(255, 244, 200, 200), 1.2))
        for dx, dy, r in ((-0.17, 0.16, 0.020), (0.19, 0.22, 0.014)):
            p.drawLine(QPointF(cx + dx * s - r * s, top + dy * s),
                       QPointF(cx + dx * s + r * s, top + dy * s))
            p.drawLine(QPointF(cx + dx * s, top + dy * s - r * s),
                       QPointF(cx + dx * s, top + dy * s + r * s))

    p.restore()


class Slime(QWidget):
    def __init__(self, cfg, size=150, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        draw_slime(p, QRectF(0, 0, self.width(), self.height()), self.cfg)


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

        task = RoundCard()
        task.setFixedHeight(146)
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

        card = RoundCard()
        card.setFixedHeight(404)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 12, 16, 12)
        cl.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(label("青史莱姆", 18, INK, 700))
        top.addWidget(chip("Lv.1", "#7FD1A2", INK))
        top.addStretch(1)
        top.addWidget(label("吃蛙记录 ›", 11, INK3, 400))
        top.addWidget(chip("等级 ›", T["brand_soft"], DEEP, 11))
        cl.addLayout(top)

        mid = QHBoxLayout()
        mid.setSpacing(6)
        eaten_box = QWidget()
        eb = QVBoxLayout(eaten_box)
        eb.setContentsMargins(0, 6, 0, 0)
        eb.setSpacing(0)
        eb.addWidget(label("今日已吃", 10.5, INK3, 400))
        eb.addWidget(label("0", 26, DEEP, 700))
        eb.addWidget(label("只", 10, INK3, 400))
        eb.addStretch(1)
        mid.addWidget(eaten_box, 0, Qt.AlignTop)
        mid.addWidget(Slime(LEVELS[0], 210), 1, Qt.AlignHCenter)
        cl.addLayout(mid)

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
        h = label("已吃 2 / 3 只 · 再吃 1 只升级为「蓝史莱姆」", 10.5, INK2, 400)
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
        root.addWidget(label("史莱姆 · 果冻质感与等级变化", 13, INK, 700))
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
            bx.addWidget(Slime(cfg, 104), 0, Qt.AlignHCenter)
            row.addWidget(box, 1)
        root.addLayout(row)
        root.addWidget(label("头顶配件：嫩芽 → 小木剑 → 铁盔 → 晶石杖 + 金冠；身体颜色与表情同步变化", 10.5, INK2, 400))
        root.addStretch(1)


a = PlanMock(); a.resize(430, 900); a.show()
app.processEvents()
a.grab().save(os.path.join(APP, "shots", "slime-plan.png"))
b = LevelsMock(); b.resize(470, 300); b.show()
app.processEvents()
b.grab().save(os.path.join(APP, "shots", "slime-levels.png"))
print("saved both")
