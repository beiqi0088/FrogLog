# -*- coding: utf-8 -*-
"""半写实精致风哥布林：征途页 + 四级形象对比。不恐怖、不幼稚。"""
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
OUT = QColor(58, 44, 34)

LEVELS = [
    dict(name="青泡泡", skin="#8FB573", skin2="#6E9455", vest="#7A5B3C",
         hat="#C2A277", hat2="#9C7C55", tool="staff", mood="calm",
         iris="#3E6B4A", trim="#E8D3A9"),
    dict(name="蓝泡泡", skin="#7FA9C4", skin2="#5C87A6", vest="#4A5F73",
         hat="#3F6488", hat2="#2E4C6A", tool="dagger", mood="smile",
         iris="#2F5E7A", trim="#DCE9F2"),
    dict(name="紫泡泡", skin="#A78FC0", skin2="#846BA2", vest="#5B4A72",
         hat="#6B4EA8", hat2="#4E3780", tool="hammer", mood="confident",
         iris="#4B3570", trim="#EFE3F7"),
    dict(name="金泡泡", skin="#C9B06A", skin2="#A38B4C", vest="#7A5A2E",
         hat="#C9A227", hat2="#8E6F14", tool="crystal", mood="proud",
         iris="#7A5A14", trim="#FBF2D6"),
]


def draw_goblin(p: QPainter, rect: QRectF, cfg: dict):
    """半写实插画风：柔和光影 + 干净线条，友好但有角色感。"""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    s = min(w, h)
    cx = x + w / 2
    top = y + h * 0.04
    skin, skin2 = QColor(cfg["skin"]), QColor(cfg["skin2"])
    vest, trim = QColor(cfg["vest"]), QColor(cfg["trim"])
    hat, hat2 = QColor(cfg["hat"]), QColor(cfg["hat2"])
    iris = QColor(cfg["iris"])
    line = QPen(OUT, max(1.1, s * 0.010), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    def L(px, py):
        return QPointF(cx + px * s, top + py * s)

    # 地面软阴影
    p.setPen(Qt.NoPen)
    g = QRadialGradient(QPointF(cx, top + s * 0.925), s * 0.26)
    g.setColorAt(0, QColor(0, 0, 0, 46))
    g.setColorAt(1, QColor(0, 0, 0, 0))
    p.setBrush(QBrush(g))
    p.drawEllipse(QRectF(cx - s * 0.28, top + s * 0.895, s * 0.56, s * 0.07))

    # ---------- 靴子 ----------
    for sx in (-1, 1):
        bx = cx + sx * s * 0.098
        p.setPen(line)
        p.setBrush(QColor("#6B4E36"))
        p.drawRoundedRect(QRectF(bx - s * 0.045, top + s * 0.815, s * 0.09, s * 0.075),
                          s * 0.02, s * 0.02)
        p.setBrush(QColor("#4A3526"))
        p.drawRoundedRect(QRectF(bx - s * 0.052, top + s * 0.868, s * 0.104, s * 0.032),
                          s * 0.014, s * 0.014)
        p.setPen(QPen(QColor(255, 235, 200, 60), 1.0))
        p.drawLine(QPointF(bx - s * 0.03, top + s * 0.83), QPointF(bx + s * 0.02, top + s * 0.83))

    # ---------- 裤子 ----------
    p.setPen(line)
    p.setBrush(QColor("#5E6B57"))
    pants = QPainterPath()
    pants.moveTo(cx - s * 0.115, top + s * 0.66)
    pants.lineTo(cx - s * 0.055, top + s * 0.66)
    pants.lineTo(cx - s * 0.05, top + s * 0.825)
    pants.lineTo(cx - s * 0.105, top + s * 0.825)
    pants.closeSubpath()
    p.drawPath(pants)
    pants2 = QPainterPath()
    pants2.moveTo(cx + s * 0.055, top + s * 0.66)
    pants2.lineTo(cx + s * 0.115, top + s * 0.66)
    pants2.lineTo(cx + s * 0.105, top + s * 0.825)
    pants2.lineTo(cx + s * 0.05, top + s * 0.825)
    pants2.closeSubpath()
    p.drawPath(pants2)
    # 膝部护具
    for sx in (-1, 1):
        p.setBrush(QColor("#8A6A46"))
        p.drawRoundedRect(QRectF(cx + sx * s * 0.098 - s * 0.032, top + s * 0.76,
                                 s * 0.064, s * 0.045), s * 0.012, s * 0.012)

    # ---------- 躯干（皮马甲） ----------
    torso = QPainterPath()
    torso.moveTo(cx - s * 0.135, top + s * 0.40)
    torso.cubicTo(cx - s * 0.185, top + s * 0.47, cx - s * 0.175, top + s * 0.60,
                  cx - s * 0.145, top + s * 0.665)
    torso.lineTo(cx + s * 0.145, top + s * 0.665)
    torso.cubicTo(cx + s * 0.175, top + s * 0.60, cx + s * 0.185, top + s * 0.47,
                  cx + s * 0.135, top + s * 0.40)
    torso.closeSubpath()
    tg = QLinearGradient(cx - s * 0.16, top + s * 0.40, cx + s * 0.16, top + s * 0.68)
    tg.setColorAt(0, vest.lighter(114))
    tg.setColorAt(0.55, vest)
    tg.setColorAt(1, vest.darker(112))
    p.setPen(line)
    p.setBrush(QBrush(tg))
    p.drawPath(torso)

    # 内衬（浅色衣领下的衬衣）
    p.setBrush(QColor(cfg["trim"]).darker(102))
    inner = QPainterPath()
    inner.moveTo(cx - s * 0.052, top + s * 0.405)
    inner.cubicTo(cx - s * 0.03, top + s * 0.46, cx + s * 0.03, top + s * 0.46,
                  cx + s * 0.052, top + s * 0.405)
    inner.lineTo(cx, top + s * 0.40)
    inner.closeSubpath()
    p.drawPath(inner)

    # 马甲门襟 + 扣子
    p.setPen(QPen(OUT, max(1.0, s * 0.009)))
    p.drawLine(L(0, 0.44), L(0, 0.655))
    for k in range(3):
        p.setBrush(QColor("#D9C08A"))
        p.drawEllipse(L(0.028, 0.475 + k * 0.055), s * 0.012, s * 0.012)

    # 腰带 + 皮袋
    p.setPen(line)
    p.setBrush(QColor("#5A4030"))
    p.drawRoundedRect(QRectF(cx - s * 0.152, top + s * 0.648, s * 0.304, s * 0.038),
                      s * 0.010, s * 0.010)
    p.setBrush(QColor("#D9A441"))
    p.drawRoundedRect(QRectF(cx - s * 0.026, top + s * 0.645, s * 0.052, s * 0.044),
                      s * 0.008, s * 0.008)
    p.setBrush(QColor("#6B4E36"))
    p.drawRoundedRect(QRectF(cx - s * 0.132, top + s * 0.668, s * 0.062, s * 0.052),
                      s * 0.012, s * 0.012)
    p.setPen(QPen(QColor(255, 235, 200, 70), 1.0))
    p.drawLine(QPointF(cx - s * 0.126, top + s * 0.678), QPointF(cx - s * 0.076, top + s * 0.678))

    # ---------- 手臂 ----------
    def arm(p0, p1, p2, width):
        pen = QPen(skin2, max(2.4, s * width), Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawLine(p0, p1)
        p.setPen(QPen(skin, max(2.4, s * width) * 0.72, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(p0, p1)
        p.setPen(QPen(skin2, max(2.2, s * width) * 0.95, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(p1, p2)

    # 左手自然垂下靠腰
    arm(L(-0.145, 0.45), L(-0.225, 0.545), L(-0.185, 0.645), 0.048)
    # 右手举起工具
    arm(L(0.145, 0.445), L(0.245, 0.405), L(0.275, 0.315), 0.048)

    def hand(pt):
        p.setPen(line)
        p.setBrush(skin.lighter(105))
        p.drawEllipse(pt, s * 0.036, s * 0.032)
        p.setBrush(QColor("#5A4030"))   # 半指手套
        p.drawRoundedRect(QRectF(pt.x() - s * 0.036, pt.y() - s * 0.004,
                                 s * 0.072, s * 0.032), s * 0.012, s * 0.012)
        p.setPen(QPen(skin2, max(1.0, s * 0.008), Qt.SolidLine, Qt.RoundCap))
        for k in (-1, 0, 1):
            p.drawLine(QPointF(pt.x() + k * s * 0.014, pt.y() + s * 0.026),
                       QPointF(pt.x() + k * s * 0.016, pt.y() + s * 0.048))

    hand(L(-0.185, 0.648))
    hand(L(0.278, 0.31))

    # ---------- 工具 ----------
    tool = cfg["tool"]
    grip = L(0.278, 0.31)
    if tool == "staff":
        # 木质长杖 + 小提灯
        p.setPen(QPen(QColor("#8A6238"), max(2.6, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.11), QPointF(grip.x() + s * 0.04, grip.y() - s * 0.20))
        p.setPen(QPen(QColor(255, 240, 205, 90), 1.0))
        p.drawLine(QPointF(grip.x() + s * 0.012, grip.y() + s * 0.09),
                   QPointF(grip.x() + s * 0.046, grip.y() - s * 0.17))
        # 灯罩
        p.setPen(line)
        p.setBrush(QColor("#5A4030"))
        p.drawRoundedRect(QRectF(grip.x() + s * 0.012, grip.y() - s * 0.245,
                                 s * 0.058, s * 0.05), s * 0.008, s * 0.008)
        p.setPen(QPen(QColor("#F1D98A"), 1.6))
        p.setBrush(QColor(255, 236, 170, 210))
        p.drawEllipse(QPointF(grip.x() + s * 0.041, grip.y() - s * 0.215), s * 0.019, s * 0.019)
        p.setPen(QPen(QColor(255, 255, 255, 160), 1.0))
        p.drawArc(QRectF(grip.x() + s * 0.022, grip.y() - s * 0.234, s * 0.038, s * 0.038),
                  40 * 16, 120 * 16)
        # 羽毛
        p.setPen(QPen(QColor("#B23A5B"), 1.2))
        p.setBrush(QColor("#C9637E"))
        p.drawEllipse(QPointF(grip.x() + s * 0.068, grip.y() - s * 0.255), s * 0.014, s * 0.028)
    elif tool == "dagger":
        p.setPen(line)
        blade = QPolygonF([
            QPointF(grip.x() - s * 0.020, grip.y() - s * 0.005),
            QPointF(grip.x() + s * 0.020, grip.y() - s * 0.005),
            QPointF(grip.x() + s * 0.014, grip.y() - s * 0.155),
            QPointF(grip.x(), grip.y() - s * 0.185),
            QPointF(grip.x() - s * 0.014, grip.y() - s * 0.155)])
        bg = QLinearGradient(grip.x() - s * 0.02, 0, grip.x() + s * 0.02, 0)
        bg.setColorAt(0, QColor("#9FB2BE"))
        bg.setColorAt(0.5, QColor("#E6F0F6"))
        bg.setColorAt(1, QColor("#8FA3B0"))
        p.setBrush(QBrush(bg))
        p.drawPolygon(blade)
        p.setPen(QPen(QColor(255, 255, 255, 170), 1.0))
        p.drawLine(QPointF(grip.x() - s * 0.004, grip.y() - s * 0.02),
                   QPointF(grip.x() + s * 0.004, grip.y() - s * 0.15))
        p.setPen(line)
        p.setBrush(QColor("#8A6A46"))
        p.drawRoundedRect(QRectF(grip.x() - s * 0.038, grip.y() - s * 0.012, s * 0.076, s * 0.026), 2, 2)
        p.setBrush(QColor("#D9A441"))
        p.drawRoundedRect(QRectF(grip.x() - s * 0.044, grip.y() - s * 0.028, s * 0.088, s * 0.014), 2, 2)
    elif tool == "hammer":
        p.setPen(QPen(QColor("#7A5330"), max(2.6, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.10), QPointF(grip.x() + s * 0.03, grip.y() - s * 0.17))
        p.setPen(line)
        hg = QLinearGradient(grip.x() - s * 0.05, 0, grip.x() + s * 0.10, 0)
        hg.setColorAt(0, QColor("#8F9AA2"))
        hg.setColorAt(0.5, QColor("#C6D0D6"))
        hg.setColorAt(1, QColor("#76828A"))
        p.setBrush(QBrush(hg))
        p.drawRoundedRect(QRectF(grip.x() - s * 0.035, grip.y() - s * 0.255,
                                 s * 0.135, s * 0.085), s * 0.012, s * 0.012)
        p.setPen(QPen(QColor(255, 255, 255, 150), 1.2))
        p.drawLine(QPointF(grip.x() - s * 0.02, grip.y() - s * 0.24),
                   QPointF(grip.x() + s * 0.085, grip.y() - s * 0.24))
    else:  # crystal
        p.setPen(QPen(QColor("#6B4A2E"), max(2.6, s * 0.024), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(grip.x(), grip.y() + s * 0.11), QPointF(grip.x() + s * 0.03, grip.y() - s * 0.19))
        p.setPen(line)
        p.setBrush(QColor("#F1D98A"))
        p.drawPolygon(QPolygonF([
            QPointF(grip.x() + s * 0.03, grip.y() - s * 0.19),
            QPointF(grip.x() + s * 0.075, grip.y() - s * 0.235),
            QPointF(grip.x() + s * 0.062, grip.y() - s * 0.30),
            QPointF(grip.x() + s * 0.014, grip.y() - s * 0.275),
            QPointF(grip.x() - s * 0.008, grip.y() - s * 0.225)]))
        p.setPen(QPen(QColor(255, 255, 255, 200), 1.2))
        p.drawLine(QPointF(grip.x() + s * 0.02, grip.y() - s * 0.225),
                   QPointF(grip.x() + s * 0.045, grip.y() - s * 0.28))
        p.setPen(QPen(QColor(255, 236, 170, 120), 1.0))
        p.drawArc(QRectF(grip.x() - s * 0.03, grip.y() - s * 0.33, s * 0.14, s * 0.14), 20 * 16, 130 * 16)

    # ---------- 头 ----------
    head = QPainterPath()
    head.moveTo(cx - s * 0.165, top + s * 0.245)
    head.cubicTo(cx - s * 0.180, top + s * 0.155, cx - s * 0.110, top + s * 0.108,
                 cx, top + s * 0.104)
    head.cubicTo(cx + s * 0.110, top + s * 0.108, cx + s * 0.180, top + s * 0.155,
                 cx + s * 0.165, top + s * 0.245)
    head.cubicTo(cx + s * 0.165, top + s * 0.320, cx + s * 0.115, top + s * 0.368,
                 cx, top + s * 0.376)
    head.cubicTo(cx - s * 0.115, top + s * 0.368, cx - s * 0.165, top + s * 0.320,
                 cx - s * 0.165, top + s * 0.245)
    head.closeSubpath()
    hg = QRadialGradient(QPointF(cx - s * 0.04, top + s * 0.19), s * 0.30)
    hg.setColorAt(0, skin.lighter(116))
    hg.setColorAt(0.6, skin)
    hg.setColorAt(1, skin2.lighter(104))
    p.setPen(line)
    p.setBrush(QBrush(hg))
    p.drawPath(head)

    # 耳朵（中等长度，圆润尖）
    for sx in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(cx + sx * s * 0.155, top + s * 0.235)
        ear.cubicTo(cx + sx * s * 0.245, top + s * 0.195,
                    cx + sx * s * 0.300, top + s * 0.180,
                    cx + sx * s * 0.322, top + s * 0.198)
        ear.cubicTo(cx + sx * s * 0.295, top + s * 0.235,
                    cx + sx * s * 0.245, top + s * 0.262,
                    cx + sx * s * 0.170, top + s * 0.280)
        ear.closeSubpath()
        p.setPen(line)
        p.setBrush(skin2.lighter(106))
        p.drawPath(ear)
        p.setPen(QPen(QColor(120, 90, 80, 90), 1.0))
        p.setBrush(QColor(150, 110, 100, 60))
        p.drawEllipse(QPointF(cx + sx * s * 0.235, top + s * 0.232), s * 0.030, s * 0.018)

    # 眉毛
    p.setPen(QPen(OUT, max(1.4, s * 0.013), Qt.SolidLine, Qt.RoundCap))
    for sx in (-1, 1):
        if cfg["mood"] == "confident":
            p.drawLine(QPointF(cx + sx * s * 0.045, top + s * 0.196),
                       QPointF(cx + sx * s * 0.115, top + s * 0.183))
        elif cfg["mood"] == "proud":
            p.drawArc(QRectF(cx + sx * s * 0.10 - s * 0.045, top + s * 0.180, s * 0.09, s * 0.030),
                      200 * 16 if sx < 0 else 340 * 16, 120 * 16)
        else:
            p.drawArc(QRectF(cx + sx * s * 0.10 - s * 0.045, top + s * 0.176, s * 0.09, s * 0.034),
                      20 * 16, 140 * 16)

    # 眼睛（杏眼 + 虹膜 + 高光）
    for sx in (-1, 1):
        ex = cx + sx * s * 0.078
        ey = top + s * 0.238
        p.setPen(QPen(OUT, max(1.0, s * 0.008)))
        p.setBrush(QColor("#FBF7EE"))
        p.drawEllipse(QPointF(ex, ey), s * 0.044, s * 0.038)
        p.setPen(Qt.NoPen)
        p.setBrush(iris)
        p.drawEllipse(QPointF(ex, ey + s * 0.002), s * 0.024, s * 0.026)
        p.setBrush(QColor("#241C15"))
        p.drawEllipse(QPointF(ex, ey + s * 0.002), s * 0.011, s * 0.013)
        p.setBrush(QColor(255, 255, 255, 220))
        p.drawEllipse(QPointF(ex + s * 0.009, ey - s * 0.010), s * 0.007, s * 0.007)
        # 上眼线
        p.setPen(QPen(OUT, max(1.2, s * 0.010), Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(ex - s * 0.046, ey - s * 0.040, s * 0.092, s * 0.062), 20 * 16, 140 * 16)

    # 鼻子（小巧圆润）
    p.setPen(line)
    p.setBrush(skin.lighter(108))
    p.drawEllipse(QPointF(cx, top + s * 0.302), s * 0.030, s * 0.024)
    p.setPen(QPen(QColor(60, 44, 34, 120), 1.0))
    p.drawArc(QRectF(cx - s * 0.030, top + s * 0.296, s * 0.060, s * 0.030), 200 * 16, 140 * 16)

    # 嘴（轻微笑，两颗小獠牙）
    if cfg["mood"] in ("confident", "proud"):
        mouth = QPainterPath()
        mouth.moveTo(cx - s * 0.052, top + s * 0.345)
        mouth.quadTo(cx + s * 0.008, top + s * 0.372, cx + s * 0.062, top + s * 0.342)
    else:
        mouth = QPainterPath()
        mouth.moveTo(cx - s * 0.048, top + s * 0.348)
        mouth.quadTo(cx, top + s * 0.366, cx + s * 0.048, top + s * 0.348)
    p.setPen(QPen(QColor("#5A3230"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawPath(mouth)
    p.setPen(line)
    p.setBrush(QColor("#FBF7EE"))
    for sx in (-1, 1):
        p.drawPolygon(QPolygonF([
            QPointF(cx + sx * s * 0.040, top + s * 0.352),
            QPointF(cx + sx * s * 0.051, top + s * 0.352),
            QPointF(cx + sx * s * 0.0455, top + s * 0.368)]))
    # 腮红
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(214, 120, 110, 42))
    for sx in (-1, 1):
        p.drawEllipse(QPointF(cx + sx * s * 0.115, top + s * 0.300), s * 0.036, s * 0.022)

    # ---------- 帽子：宽檐软帽 + 羽毛 ----------
    base_y = top + s * 0.150
    # 帽檐
    p.setPen(line)
    brim = QPainterPath()
    brim.moveTo(cx - s * 0.235, base_y + s * 0.020)
    brim.cubicTo(cx - s * 0.235, base_y - s * 0.028, cx + s * 0.235, base_y - s * 0.028,
                 cx + s * 0.235, base_y + s * 0.020)
    brim.cubicTo(cx + s * 0.235, base_y + s * 0.060, cx - s * 0.235, base_y + s * 0.060,
                 cx - s * 0.235, base_y + s * 0.020)
    brim.closeSubpath()
    bg = QLinearGradient(0, base_y - s * 0.04, 0, base_y + s * 0.06)
    bg.setColorAt(0, hat.lighter(112))
    bg.setColorAt(1, hat2)
    p.setBrush(QBrush(bg))
    p.drawPath(brim)
    # 帽冠（软塌）
    crown = QPainterPath()
    crown.moveTo(cx - s * 0.150, base_y + s * 0.014)
    crown.cubicTo(cx - s * 0.170, base_y - s * 0.115, cx - s * 0.075, base_y - s * 0.160,
                  cx - s * 0.005, base_y - s * 0.150)
    crown.cubicTo(cx + s * 0.085, base_y - s * 0.140, cx + s * 0.170, base_y - s * 0.095,
                  cx + s * 0.155, base_y + s * 0.014)
    crown.closeSubpath()
    cg = QLinearGradient(cx - s * 0.15, base_y - s * 0.16, cx + s * 0.15, base_y)
    cg.setColorAt(0, hat.lighter(118))
    cg.setColorAt(0.55, hat)
    cg.setColorAt(1, hat2)
    p.setBrush(QBrush(cg))
    p.drawPath(crown)
    # 帽带 + 铜扣
    p.setPen(QPen(OUT, max(1.0, s * 0.009)))
    p.setBrush(hat2.darker(110))
    p.drawRoundedRect(QRectF(cx - s * 0.152, base_y - s * 0.030, s * 0.304, s * 0.040),
                      s * 0.010, s * 0.010)
    p.setBrush(QColor("#D9A441"))
    p.drawRoundedRect(QRectF(cx + s * 0.030, base_y - s * 0.028, s * 0.040, s * 0.036),
                      s * 0.006, s * 0.006)
    # 羽毛
    feather = QPainterPath()
    feather.moveTo(cx + s * 0.105, base_y - s * 0.075)
    feather.cubicTo(cx + s * 0.150, base_y - s * 0.150, cx + s * 0.185, base_y - s * 0.205,
                    cx + s * 0.215, base_y - s * 0.215)
    feather.cubicTo(cx + s * 0.190, base_y - s * 0.155, cx + s * 0.155, base_y - s * 0.100,
                    cx + s * 0.118, base_y - s * 0.062)
    p.setPen(QPen(OUT, max(0.9, s * 0.008)))
    p.setBrush(QColor("#C9637E"))
    p.drawPath(feather)
    p.setPen(QPen(QColor(255, 235, 240, 110), 1.0))
    p.drawLine(QPointF(cx + s * 0.118, base_y - s * 0.070),
               QPointF(cx + s * 0.205, base_y - s * 0.205))

    # 边缘光（左上）
    p.setPen(QPen(QColor(255, 250, 235, 70), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(cx - s * 0.172, top + s * 0.108, s * 0.29, s * 0.26), 100 * 16, 70 * 16)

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
        top.addWidget(chip("Lv.1", "#8FB573"))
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
        root.addWidget(label("哥布林 · 半写实精致风（帽子/皮肤/工具/表情逐级变化）", 13, INK, 700))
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
            bx.addWidget(Goblin(cfg, 96), 0, Qt.AlignHCenter)
            row.addWidget(box, 1)
        root.addLayout(row)
        root.addWidget(label("装备：木杖提灯 → 银匕首 → 战锤 → 晶石法杖；帽色/羽饰/皮肤/表情同步变化", 10.5, INK2, 400))
        root.addStretch(1)


a = PlanMock(); a.resize(430, 900); a.show()
app.processEvents()
a.grab().save(os.path.join(APP, "shots", "goblin-soft-plan.png"))
b = LevelsMock(); b.resize(470, 300); b.show()
app.processEvents()
b.grab().save(os.path.join(APP, "shots", "goblin-soft-levels.png"))
print("saved both")
