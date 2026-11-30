# -*- coding: utf-8 -*-
"""写实风哥布林效果图：征途页 + 四级装备对比。"""
import os, sys, math, random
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
OUT = QColor(26, 20, 15)

LEVELS = [
    dict(name="青泡泡", skin="#6E7F4E", skin2="#495A32", hood="#6B5A42",
         hood2="#4E4130", tool="spear", mood="snarl", eye="#C9B25B"),
    dict(name="蓝泡泡", skin="#5E7580", skin2="#3D515B", hood="#4A5A66",
         hood2="#33424C", tool="dagger", mood="grin", eye="#D9C06A"),
    dict(name="紫泡泡", skin="#6C5F7B", skin2="#4A3F58", hood="#4B3F5C",
         hood2="#332A42", tool="club", mood="glare", eye="#E0B45C"),
    dict(name="金泡泡", skin="#8A7A4E", skin2="#5F5233", hood="#6B4E2E",
         hood2="#4A3520", tool="staff", mood="sneer", eye="#F0C766"),
]


def _hatch(p, rect, color, step, angle=0, alpha=90):
    """在一小块区域里画斜线阴影，制造写实质感。"""
    p.save()
    p.setClipRect(rect)
    c = QColor(color)
    c.setAlpha(alpha)
    p.setPen(QPen(c, 1.0))
    x0, y0 = rect.left() - rect.height(), rect.top()
    end = rect.right() + rect.height()
    x = x0
    while x < end:
        p.drawLine(QPointF(x, rect.bottom()), QPointF(x + rect.height(), rect.top()))
        x += step
    p.restore()


def draw_goblin(p: QPainter, rect: QRectF, cfg: dict):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    s = min(w, h)
    cx = x + w / 2
    top = y + h * 0.02
    skin, skin2 = QColor(cfg["skin"]), QColor(cfg["skin2"])
    hood, hood2 = QColor(cfg["hood"]), QColor(cfg["hood2"])
    eye_c = QColor(cfg["eye"])
    rnd = random.Random(7)

    def L(px, py):
        return QPointF(cx + px * s, top + py * s)

    # 地面阴影
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 55))
    p.drawEllipse(QRectF(cx - s * 0.28, top + s * 0.905, s * 0.56, s * 0.06))

    # ---------- 腿 ----------
    for sx in (-1, 1):
        lx = cx + sx * s * 0.10
        leg = QPainterPath()
        leg.moveTo(lx - s * 0.055, top + s * 0.70)
        leg.cubicTo(lx - s * 0.06, top + s * 0.78, lx - s * 0.05, top + s * 0.85,
                    lx - s * 0.035, top + s * 0.88)
        leg.lineTo(lx + s * 0.035, top + s * 0.88)
        leg.cubicTo(lx + s * 0.05, top + s * 0.85, lx + s * 0.06, top + s * 0.78,
                    lx + s * 0.055, top + s * 0.70)
        leg.closeSubpath()
        p.setPen(QPen(OUT, max(1.2, s * 0.011), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(skin2.darker(112))
        p.drawPath(leg)
        _hatch(p, QRectF(lx - s * 0.06, top + s * 0.70, s * 0.12, s * 0.19), OUT, s * 0.05)
        # 爪足
        p.setBrush(QColor("#3B2E22"))
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        foot = QPainterPath()
        foot.moveTo(lx - s * 0.045, top + s * 0.87)
        foot.lineTo(lx - s * 0.075, top + s * 0.905)
        foot.lineTo(lx - s * 0.02, top + s * 0.90)
        foot.lineTo(lx + s * 0.005, top + s * 0.925)
        foot.lineTo(lx + s * 0.03, top + s * 0.90)
        foot.lineTo(lx + s * 0.075, top + s * 0.905)
        foot.lineTo(lx + s * 0.045, top + s * 0.87)
        foot.closeSubpath()
        p.drawPath(foot)

    # ---------- 躯干 ----------
    torso = QPainterPath()
    torso.moveTo(cx - s * 0.155, top + s * 0.415)
    torso.cubicTo(cx - s * 0.235, top + s * 0.48, cx - s * 0.245, top + s * 0.62,
                  cx - s * 0.195, top + s * 0.70)
    torso.lineTo(cx - s * 0.145, top + s * 0.705)
    torso.cubicTo(cx - s * 0.10, top + s * 0.66, cx - s * 0.06, top + s * 0.60,
                  cx - s * 0.04, top + s * 0.545)
    torso.lineTo(cx + s * 0.005, top + s * 0.53)
    torso.cubicTo(cx + s * 0.05, top + s * 0.60, cx + s * 0.09, top + s * 0.66,
                  cx + s * 0.145, top + s * 0.705)
    torso.lineTo(cx + s * 0.195, top + s * 0.70)
    torso.cubicTo(cx + s * 0.245, top + s * 0.62, cx + s * 0.235, top + s * 0.48,
                  cx + s * 0.155, top + s * 0.415)
    torso.closeSubpath()
    tg = QLinearGradient(cx - s * 0.2, 0, cx + s * 0.2, 0)
    tg.setColorAt(0, skin2.darker(115))
    tg.setColorAt(0.45, skin.lighter(106))
    tg.setColorAt(1, skin2)
    p.setPen(QPen(OUT, max(1.3, s * 0.012), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QBrush(tg))
    p.drawPath(torso)
    _hatch(p, QRectF(cx - s * 0.25, top + s * 0.42, s * 0.30, s * 0.29), OUT, s * 0.045)
    # 胸肌 / 腹肌线
    p.setPen(QPen(QColor(30, 24, 18, 130), max(1.0, s * 0.008), Qt.SolidLine, Qt.RoundCap))
    p.drawArc(QRectF(cx - s * 0.135, top + s * 0.455, s * 0.13, s * 0.085), 20 * 16, 140 * 16)
    p.drawArc(QRectF(cx + s * 0.005, top + s * 0.455, s * 0.13, s * 0.085), 20 * 16, 140 * 16)
    p.drawLine(L(-0.055, 0.60), L(0.0, 0.615))
    p.drawLine(L(0.0, 0.615), L(0.055, 0.60))
    p.drawLine(L(0.0, 0.53), L(0.0, 0.655))
    # 肚脐
    p.setPen(QPen(QColor(30, 24, 18, 160), max(1.0, s * 0.008)))
    p.drawLine(L(-0.012, 0.665), L(0.012, 0.665))
    # 疤痕
    p.setPen(QPen(QColor(150, 120, 100, 200), max(1.2, s * 0.010), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(L(-0.16, 0.52), L(-0.10, 0.60))
    p.drawLine(L(-0.145, 0.545), L(-0.125, 0.535))
    p.drawLine(L(0.11, 0.50), L(0.15, 0.56))

    # 皮质斜胸带 + 护肩
    p.setPen(QPen(OUT, max(1.1, s * 0.009)))
    p.setBrush(QColor("#4A3826"))
    strap = QPolygonF([L(-0.145, 0.445), L(-0.075, 0.435),
                       L(0.145, 0.655), L(0.075, 0.665)])
    p.drawPolygon(strap)
    p.setPen(QPen(QColor(200, 180, 140, 90), 1.0, Qt.DashLine))
    p.drawLine(L(-0.115, 0.475), L(0.105, 0.645))
    for sx in (-1, 1):
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        p.setBrush(QColor("#5A4630"))
        p.drawEllipse(L(sx * 0.175, 0.445), s * 0.048, s * 0.036)

    # 兽皮腰带 + 骨扣
    p.setPen(QPen(OUT, max(1.2, s * 0.010)))
    p.setBrush(QColor("#4A3826"))
    p.drawRoundedRect(QRectF(cx - s * 0.19, top + s * 0.685, s * 0.38, s * 0.05),
                      s * 0.010, s * 0.010)
    p.setBrush(QColor("#8C7A5A"))
    p.drawEllipse(QPointF(cx, top + s * 0.71), s * 0.026, s * 0.026)
    p.setPen(QPen(QColor(30, 24, 18, 180), max(1.0, s * 0.008)))
    p.drawLine(QPointF(cx - s * 0.026, top + s * 0.71), QPointF(cx + s * 0.026, top + s * 0.71))
    p.drawLine(QPointF(cx, top + s * 0.684), QPointF(cx, top + s * 0.736))

    # ---------- 手臂 ----------
    def limb(p0, p1, p2, width):
        pen = QPen(skin2.darker(108), max(2.2, s * width), Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawLine(p0, p1)
        p.drawLine(p1, p2)

    # 左手叉腰
    limb(L(-0.195, 0.445), L(-0.285, 0.545), L(-0.195, 0.665), 0.050)
    # 右手举起
    limb(L(0.195, 0.44), L(0.295, 0.395), L(0.318, 0.305), 0.050)

    def hand(pt, claw_dir=0):
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        p.setBrush(skin.lighter(104))
        p.drawEllipse(pt, s * 0.042, s * 0.038)
        p.setPen(QPen(QColor("#D9CDB4"), max(1.0, s * 0.008), Qt.SolidLine, Qt.RoundCap))
        for k in (-1, 0, 1):
            p.drawLine(QPointF(pt.x() + k * s * 0.016, pt.y() + s * 0.02),
                       QPointF(pt.x() + k * s * 0.022, pt.y() + s * 0.052 + claw_dir))

    hand(L(-0.19, 0.668))
    hand(L(0.318, 0.30))

    # ---------- 工具 ----------
    tool = cfg["tool"]
    grip = L(0.318, 0.30)
    if tool == "spear":
        p.setPen(QPen(QColor("#7A5C3A"), max(2.2, s * 0.022), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.06), QPointF(grip.x() + s * 0.035, grip.y() - s * 0.30))
        p.setPen(QPen(OUT, max(1.0, s * 0.008)))
        p.setBrush(QColor("#8C8C86"))
        p.drawPolygon(QPolygonF([
            QPointF(grip.x() + s * 0.020, grip.y() - s * 0.295),
            QPointF(grip.x() + s * 0.052, grip.y() - s * 0.395),
            QPointF(grip.x() + s * 0.064, grip.y() - s * 0.288)]))
        p.setBrush(QColor("#6F5A3E"))
        p.drawLine(QPointF(grip.x() + s * 0.026, grip.y() - s * 0.30),
                   QPointF(grip.x() + s * 0.058, grip.y() - s * 0.30))
        p.setPen(QPen(QColor("#B9B3A2"), 1.0))
        for d in (-0.34, -0.32, -0.30):
            p.drawLine(QPointF(grip.x() + s * 0.048, grip.y() + s * d),
                       QPointF(grip.x() + s * 0.055, grip.y() + s * (d - 0.01)))
    elif tool == "dagger":
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        blade = QPolygonF([
            QPointF(grip.x() - s * 0.030, grip.y() - s * 0.01),
            QPointF(grip.x() + s * 0.030, grip.y() - s * 0.01),
            QPointF(grip.x() + s * 0.022, grip.y() - s * 0.19),
            QPointF(grip.x() + s * 0.006, grip.y() - s * 0.235),
            QPointF(grip.x() - s * 0.014, grip.y() - s * 0.185)])
        bg2 = QLinearGradient(grip.x() - s * 0.03, 0, grip.x() + s * 0.03, 0)
        bg2.setColorAt(0, QColor("#7E878C"))
        bg2.setColorAt(0.5, QColor("#C6CFD4"))
        bg2.setColorAt(1, QColor("#69737A"))
        p.setBrush(QBrush(bg2))
        p.drawPolygon(blade)
        p.setPen(QPen(QColor(140, 90, 60, 190), 1.2))
        p.drawLine(QPointF(grip.x() - s * 0.012, grip.y() - s * 0.055),
                   QPointF(grip.x() + s * 0.016, grip.y() - s * 0.14))
        p.setPen(QPen(OUT, 1.2))
        p.setBrush(QColor("#5A4030"))
        p.drawRoundedRect(QRectF(grip.x() - s * 0.048, grip.y() - s * 0.012, s * 0.096, s * 0.03), 2, 2)
        p.setBrush(QColor("#8C7A5A"))
        p.drawRoundedRect(QRectF(grip.x() - s * 0.056, grip.y() - s * 0.030, s * 0.112, s * 0.016), 2, 2)
    elif tool == "club":
        p.setPen(QPen(QColor("#6B4B2C"), max(2.6, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.08), QPointF(grip.x() + s * 0.045, grip.y() - s * 0.12))
        p.setPen(QPen(OUT, max(1.2, s * 0.010)))
        cg = QRadialGradient(QPointF(grip.x() + s * 0.035, grip.y() - s * 0.215), s * 0.10)
        cg.setColorAt(0, QColor("#8C7346"))
        cg.setColorAt(1, QColor("#54402A"))
        p.setBrush(QBrush(cg))
        p.drawEllipse(QPointF(grip.x() + s * 0.05, grip.y() - s * 0.215), s * 0.082, s * 0.088)
        p.setPen(QPen(QColor("#B0B6BA"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
        for a in (-70, -20, 30, 80, 130):
            ar = math.radians(a)
            p.drawLine(QPointF(grip.x() + s * 0.05 + math.cos(ar) * s * 0.06,
                               grip.y() - s * 0.215 + math.sin(ar) * s * 0.065),
                       QPointF(grip.x() + s * 0.05 + math.cos(ar) * s * 0.105,
                               grip.y() - s * 0.215 + math.sin(ar) * s * 0.11))
    else:  # staff
        p.setPen(QPen(QColor("#5E4630"), max(2.6, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.10), QPointF(grip.x() + s * 0.04, grip.y() - s * 0.28))
        p.setPen(QPen(OUT, max(1.2, s * 0.010)))
        p.setBrush(QColor("#D8CBB0"))
        skull_c = QPointF(grip.x() + s * 0.04, grip.y() - s * 0.315)
        p.drawEllipse(skull_c, s * 0.058, s * 0.052)
        p.setBrush(QColor("#2A231B"))
        p.drawEllipse(QPointF(skull_c.x() - s * 0.022, skull_c.y() - s * 0.008), s * 0.014, s * 0.016)
        p.drawEllipse(QPointF(skull_c.x() + s * 0.022, skull_c.y() - s * 0.008), s * 0.014, s * 0.016)
        p.setPen(QPen(QColor("#2A231B"), 1.1))
        p.drawLine(QPointF(skull_c.x() - s * 0.012, skull_c.y() + s * 0.03),
                   QPointF(skull_c.x() + s * 0.012, skull_c.y() + s * 0.03))
        p.setPen(QPen(QColor("#6F8FA0"), 1.0))
        p.drawArc(QRectF(skull_c.x() - s * 0.06, skull_c.y() - s * 0.06, s * 0.12, s * 0.12),
                  30 * 16, 110 * 16)

    # ---------- 头 ----------
    # 颅骨：额头窄、颅顶向后
    head = QPainterPath()
    head.moveTo(cx - s * 0.175, top + s * 0.245)
    head.cubicTo(cx - s * 0.195, top + s * 0.155, cx - s * 0.13, top + s * 0.105,
                 cx - s * 0.02, top + s * 0.100)
    head.cubicTo(cx + s * 0.10, top + s * 0.098, cx + s * 0.185, top + s * 0.155,
                 cx + s * 0.185, top + s * 0.245)
    head.cubicTo(cx + s * 0.185, top + s * 0.315, cx + s * 0.135, top + s * 0.365,
                 cx + s * 0.075, top + s * 0.372)
    head.lineTo(cx - s * 0.075, top + s * 0.372)
    head.cubicTo(cx - s * 0.135, top + s * 0.365, cx - s * 0.175, top + s * 0.315,
                 cx - s * 0.175, top + s * 0.245)
    head.closeSubpath()
    hg = QLinearGradient(cx - s * 0.18, top + s * 0.10, cx + s * 0.18, top + s * 0.37)
    hg.setColorAt(0, skin.lighter(108))
    hg.setColorAt(0.5, skin)
    hg.setColorAt(1, skin2)
    p.setPen(QPen(OUT, max(1.3, s * 0.012), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QBrush(hg))
    p.drawPath(head)

    # 耳朵（长而尖，带缺口）
    for sx in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(cx + sx * s * 0.165, top + s * 0.235)
        ear.cubicTo(cx + sx * s * 0.27, top + s * 0.175,
                    cx + sx * s * 0.335, top + s * 0.135,
                    cx + sx * s * 0.36, top + s * 0.155)
        ear.cubicTo(cx + sx * s * 0.33, top + s * 0.20,
                    cx + sx * s * 0.30, top + s * 0.225,
                    cx + sx * s * 0.275, top + s * 0.245)
        ear.cubicTo(cx + sx * s * 0.24, top + s * 0.275,
                    cx + sx * s * 0.19, top + s * 0.285,
                    cx + sx * s * 0.165, top + s * 0.285)
        ear.closeSubpath()
        p.setPen(QPen(OUT, max(1.2, s * 0.011)))
        p.setBrush(skin2.lighter(104))
        p.drawPath(ear)
        # 耳内
        p.setPen(QPen(QColor(30, 24, 18, 120), 1.0))
        p.setBrush(QColor(120, 90, 80, 120))
        inner = QPainterPath()
        inner.moveTo(cx + sx * s * 0.19, top + s * 0.235)
        inner.cubicTo(cx + sx * s * 0.26, top + s * 0.195,
                      cx + sx * s * 0.30, top + s * 0.175,
                      cx + sx * s * 0.32, top + s * 0.185)
        inner.cubicTo(cx + sx * s * 0.29, top + s * 0.225,
                      cx + sx * s * 0.24, top + s * 0.25,
                      cx + sx * s * 0.19, top + s * 0.255)
        p.drawPath(inner)

    # 眉骨阴影
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(30, 24, 18, 55))
    p.drawRoundedRect(QRectF(cx - s * 0.155, top + s * 0.185, s * 0.31, s * 0.045),
                      s * 0.02, s * 0.02)

    # 眼睛（深眼窝，小黄眼）
    for sx in (-1, 1):
        ex = cx + sx * s * 0.082
        ey = top + s * 0.240
        p.setPen(QPen(OUT, max(1.0, s * 0.008)))
        p.setBrush(QColor("#221B14"))
        p.drawEllipse(QPointF(ex, ey), s * 0.058, s * 0.042)
        p.setPen(Qt.NoPen)
        p.setBrush(eye_c)
        p.drawEllipse(QPointF(ex, ey + s * 0.002), s * 0.030, s * 0.024)
        p.setBrush(QColor("#1A140F"))
        p.drawEllipse(QPointF(ex, ey + s * 0.002), s * 0.012, s * 0.020)
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawEllipse(QPointF(ex + s * 0.008, ey - s * 0.008), s * 0.006, s * 0.006)
        # 眼袋 + 皱纹
        p.setPen(QPen(QColor(30, 24, 18, 130), max(0.9, s * 0.007)))
        p.drawArc(QRectF(ex - s * 0.045, ey + s * 0.018, s * 0.09, s * 0.03), 200 * 16, 140 * 16)
        if cfg["mood"] in ("glare", "snarl"):
            p.setPen(QPen(QColor(30, 24, 18, 200), max(1.3, s * 0.011), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(ex - sx * s * 0.052, ey - s * 0.050),
                       QPointF(ex + sx * s * 0.050, ey - s * 0.028))
        elif cfg["mood"] == "sneer":
            p.setPen(QPen(QColor(30, 24, 18, 190), max(1.1, s * 0.009)))
            p.drawLine(QPointF(ex - sx * s * 0.05, ey - s * 0.046),
                       QPointF(ex + sx * s * 0.045, ey - s * 0.052))

    # 鹰钩鼻
    nose = QPainterPath()
    nose.moveTo(cx - s * 0.022, top + s * 0.255)
    nose.cubicTo(cx - s * 0.035, top + s * 0.305, cx - s * 0.060, top + s * 0.335,
                 cx - s * 0.030, top + s * 0.345)
    nose.cubicTo(cx - s * 0.010, top + s * 0.352, cx + s * 0.018, top + s * 0.345,
                 cx + s * 0.024, top + s * 0.330)
    nose.cubicTo(cx + s * 0.028, top + s * 0.290, cx + s * 0.016, top + s * 0.265,
                 cx + s * 0.022, top + s * 0.255)
    p.setPen(QPen(OUT, max(1.1, s * 0.010)))
    p.setBrush(skin.lighter(112))
    p.drawPath(nose)
    p.setPen(QPen(QColor(30, 24, 18, 150), max(0.9, s * 0.007)))
    p.drawEllipse(QPointF(cx - s * 0.012, top + s * 0.342), s * 0.008, s * 0.006)
    p.drawEllipse(QPointF(cx + s * 0.012, top + s * 0.342), s * 0.008, s * 0.006)

    # 嘴：宽、薄唇、尖牙
    mouth = QPainterPath()
    mouth.moveTo(cx - s * 0.098, top + s * 0.378)
    mouth.cubicTo(cx - s * 0.05, top + s * 0.402, cx + s * 0.05, top + s * 0.402,
                  cx + s * 0.098, top + s * 0.378)
    mouth.cubicTo(cx + s * 0.05, top + s * 0.428, cx - s * 0.05, top + s * 0.428,
                  cx - s * 0.098, top + s * 0.378)
    p.setPen(QPen(OUT, max(1.2, s * 0.010)))
    p.setBrush(QColor("#3A1E1C"))
    p.drawPath(mouth)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#D8CBB0"))
    for k in range(-2, 3):
        bx = cx + k * s * 0.032
        p.drawPolygon(QPolygonF([QPointF(bx - s * 0.012, top + s * 0.392),
                                 QPointF(bx + s * 0.012, top + s * 0.392),
                                 QPointF(bx, top + s * 0.416)]))
    # 下獠牙
    p.drawPolygon(QPolygonF([QPointF(cx - s * 0.085, top + s * 0.408),
                             QPointF(cx - s * 0.068, top + s * 0.408),
                             QPointF(cx - s * 0.076, top + s * 0.435)]))
    p.drawPolygon(QPolygonF([QPointF(cx + s * 0.068, top + s * 0.408),
                             QPointF(cx + s * 0.085, top + s * 0.408),
                             QPointF(cx + s * 0.076, top + s * 0.435)]))
    # 下巴皱纹
    p.setPen(QPen(QColor(30, 24, 18, 110), max(0.9, s * 0.007)))
    p.drawArc(QRectF(cx - s * 0.07, top + s * 0.40, s * 0.14, s * 0.05), 200 * 16, 140 * 16)

    # 疣 + 斑点
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(30, 24, 18, 60))
    for dx, dy, r in ((-0.13, 0.30, 0.012), (0.14, 0.27, 0.010), (-0.10, 0.34, 0.007)):
        p.drawEllipse(L(dx, dy), s * r, s * r)

    # 脸疤
    p.setPen(QPen(QColor(160, 120, 100, 190), max(1.0, s * 0.008), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(L(-0.145, 0.20), L(-0.115, 0.285))

    # ---------- 兜帽（破旧皮革尖帽） ----------
    base_y = top + s * 0.170
    # 兜帽主体
    hoodp = QPainterPath()
    hoodp.moveTo(cx - s * 0.185, base_y + s * 0.02)
    hoodp.cubicTo(cx - s * 0.20, top + s * 0.115, cx - s * 0.115, top + s * 0.075,
                  cx - s * 0.02, top + s * 0.070)
    hoodp.cubicTo(cx + s * 0.085, top + s * 0.066, cx + s * 0.155, top + s * 0.105,
                  cx + s * 0.185, top + s * 0.170)
    hoodp.closeSubpath()
    hg2 = QLinearGradient(cx - s * 0.18, top + s * 0.07, cx + s * 0.18, top + s * 0.18)
    hg2.setColorAt(0, hood.lighter(112))
    hg2.setColorAt(0.55, hood)
    hg2.setColorAt(1, hood2)
    p.setPen(QPen(OUT, max(1.3, s * 0.012), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QBrush(hg2))
    p.drawPath(hoodp)
    _hatch(p, QRectF(cx - s * 0.19, top + s * 0.07, s * 0.19, s * 0.11), OUT, s * 0.038)
    # 尖顶（向后折）
    tip = QPainterPath()
    tip.moveTo(cx - s * 0.06, top + s * 0.078)
    tip.cubicTo(cx - s * 0.02, top + s * 0.028, cx + s * 0.09, top + s * 0.012,
                cx + s * 0.155, top + s * 0.02)
    tip.cubicTo(cx + s * 0.10, top + s * 0.045, cx + s * 0.05, top + s * 0.062,
                cx + s * 0.05, top + s * 0.082)
    p.setBrush(QBrush(hg2))
    p.drawPath(tip)
    # 皮革缝线
    p.setPen(QPen(QColor(210, 190, 150, 130), 1.0, Qt.DashLine))
    p.drawArc(QRectF(cx - s * 0.15, top + s * 0.085, s * 0.30, s * 0.08), 200 * 16, 140 * 16)
    # 铁质帽扣
    p.setPen(QPen(OUT, 1.0))
    p.setBrush(QColor("#6E6A60"))
    p.drawRoundedRect(QRectF(cx + s * 0.055, top + s * 0.135, s * 0.045, s * 0.038), 2, 2)
    p.setPen(QPen(QColor("#2A231B"), 1.0))
    p.drawLine(QPointF(cx + s * 0.070, top + s * 0.145), QPointF(cx + s * 0.086, top + s * 0.162))
    # 破口
    p.setPen(QPen(QColor(30, 24, 18, 160), 1.2))
    p.drawLine(QPointF(cx - s * 0.115, top + s * 0.105), QPointF(cx - s * 0.088, top + s * 0.125))

    # 骨项链
    p.setPen(QPen(QColor("#8C7A5A"), max(1.0, s * 0.008)))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(cx - s * 0.115, top + s * 0.40, s * 0.23, s * 0.10), 200 * 16, 140 * 16)
    p.setPen(QPen(OUT, 1.0))
    p.setBrush(QColor("#D8CBB0"))
    for k in range(4):
        bx = cx + (k - 1.5) * s * 0.038
        by = top + s * 0.465 + abs(k - 1.5) * s * 0.008
        p.drawEllipse(QPointF(bx, by), s * 0.011, s * 0.016)

    p.restore()


class Goblin(QWidget):
    def __init__(self, cfg, size=150, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setFixedSize(size, int(size * 1.06))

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
        top.addWidget(label("青泡泡", 18, INK, 700))
        top.addWidget(chip("Lv.1", "#7FB86F"))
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
        mid.addWidget(Goblin(LEVELS[0], 196), 1, Qt.AlignHCenter)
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
        root.addWidget(label("写实哥布林 · 等级装备变化", 13, INK, 700))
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
            bx.addWidget(Goblin(cfg, 94), 0, Qt.AlignHCenter)
            row.addWidget(box, 1)
        root.addLayout(row)
        root.addWidget(label("装备：尖木矛 → 锈匕首 → 钉头狼牙棒 → 骨杖；帽色/皮肤/表情/伤疤同步变化", 10.5, INK2, 400))
        root.addStretch(1)


a = PlanMock(); a.resize(430, 900); a.show()
app.processEvents()
a.grab().save(os.path.join(APP, "shots", "goblin-real-plan.png"))
b = LevelsMock(); b.resize(470, 300); b.show()
app.processEvents()
b.grab().save(os.path.join(APP, "shots", "goblin-real-levels.png"))
print("saved both")
