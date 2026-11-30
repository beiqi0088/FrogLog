# -*- coding: utf-8 -*-
"""史莱姆怪物：果冻质感 + 四级帽子 / 背装 / 表情。

一个史莱姆 = 吃掉的青蛙等级。12 个等级按 3 级一档，共 4 套外观：
  0-2 嫩芽 + 木剑 + 呆萌
  3-5 草帽 + 铁剑 + 弯眼笑
  6-8 铁盔 + 战锤 + 半眯坏笑
  9+  金冠 + 晶石杖 + 星星眼
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QWidget

OUT = QColor(46, 56, 48)

TIERS = [
    dict(hat="sprout", back="wood", mood="calm"),
    dict(hat="straw", back="sword", mood="happy"),
    dict(hat="helm", back="hammer", mood="smug"),
    dict(hat="crown", back="staff", mood="proud"),
]


def slime_cfg(idx: int, color: str) -> dict:
    """按等级序号取外观配置；颜色沿用怪物图鉴里的主色。"""
    base = QColor(color)
    tier = TIERS[max(0, min(len(TIERS) - 1, idx // 3))]
    return dict(
        body=base.name(),
        deep=base.darker(160).name(),
        light=base.lighter(150).name(),
        hat=tier["hat"], back=tier["back"], mood=tier["mood"],
    )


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
    edge = QPen(QColor(deep.darker(140)), max(1.0, s * 0.011),
                Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    def L(px, py):
        return QPointF(cx + px * s, top + py * s)

    # 地面水渍
    p.setPen(Qt.NoPen)
    pud = QRadialGradient(QPointF(cx, base + s * 0.03), s * 0.30)
    pc = QColor(deep)
    pc.setAlpha(70)
    pud.setColorAt(0, pc)
    pud.setColorAt(1, QColor(0, 0, 0, 0))
    p.setBrush(QBrush(pud))
    p.drawEllipse(QRectF(cx - s * 0.33, base - s * 0.02, s * 0.66, s * 0.11))

    tipx = cx + s * 0.015

    # ---------- 背后装备（先画，压在身体后面） ----------
    p.save()
    p.translate(cx + s * 0.175, base - s * 0.26)
    p.rotate(30)
    p.scale(1.18, 1.18)
    back = cfg["back"]
    if back == "wood":
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        p.setBrush(QColor("#C9A87A"))
        p.drawRoundedRect(QRectF(-s * 0.026, -s * 0.30, s * 0.052, s * 0.235), 3, 3)
        p.setBrush(QColor("#8A6238"))
        p.drawRoundedRect(QRectF(-s * 0.062, -s * 0.085, s * 0.124, s * 0.028), 3, 3)
        p.setBrush(QColor("#6B4A2E"))
        p.drawRoundedRect(QRectF(-s * 0.022, -s * 0.062, s * 0.044, s * 0.095), 3, 3)
        p.setBrush(QColor("#D9A441"))
        p.drawEllipse(QPointF(0, -s * 0.062), s * 0.018, s * 0.018)
    elif back == "sword":
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        bg2 = QLinearGradient(-s * 0.03, 0, s * 0.03, 0)
        bg2.setColorAt(0, QColor("#93A6B2"))
        bg2.setColorAt(0.5, QColor("#E4EEF5"))
        bg2.setColorAt(1, QColor("#7F929E"))
        p.setBrush(QBrush(bg2))
        p.drawPolygon(QPolygonF([
            QPointF(-s * 0.030, -s * 0.10), QPointF(s * 0.030, -s * 0.10),
            QPointF(s * 0.024, -s * 0.345), QPointF(0, -s * 0.385),
            QPointF(-s * 0.024, -s * 0.345)]))
        p.setPen(QPen(QColor(255, 255, 255, 190), 1.1))
        p.drawLine(QPointF(-s * 0.006, -s * 0.12), QPointF(-s * 0.002, -s * 0.34))
        p.setPen(QPen(OUT, max(1.0, s * 0.008)))
        p.setBrush(QColor("#C9A227"))
        p.drawRoundedRect(QRectF(-s * 0.075, -s * 0.10, s * 0.15, s * 0.030), 3, 3)
        p.setBrush(QColor("#6B4A2E"))
        p.drawRoundedRect(QRectF(-s * 0.022, -s * 0.072, s * 0.044, s * 0.105), 3, 3)
    elif back == "hammer":
        p.setPen(QPen(QColor("#7A5330"), max(2.2, s * 0.020), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, s * 0.10), QPointF(0, -s * 0.26))
        p.setPen(QPen(OUT, max(1.1, s * 0.009)))
        hg = QLinearGradient(-s * 0.09, 0, s * 0.09, 0)
        hg.setColorAt(0, QColor("#8F9AA2"))
        hg.setColorAt(0.5, QColor("#D3DDE3"))
        hg.setColorAt(1, QColor("#77838B"))
        p.setBrush(QBrush(hg))
        p.drawRoundedRect(QRectF(-s * 0.085, -s * 0.335, s * 0.17, s * 0.095), s * 0.014, s * 0.014)
        p.setBrush(QColor("#5C6870"))
        for dx in (-0.055, 0.0, 0.055):
            p.drawEllipse(QPointF(dx * s, -s * 0.287), s * 0.010, s * 0.010)
        p.setBrush(QColor("#8A6238"))
        p.drawRoundedRect(QRectF(-s * 0.020, -s * 0.245, s * 0.040, s * 0.055), 3, 3)
    else:
        p.setPen(QPen(QColor("#6B4A2E"), max(2.4, s * 0.022), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, s * 0.12), QPointF(0, -s * 0.26))
        p.setPen(QPen(QColor(140, 110, 30), max(1.0, s * 0.008)))
        p.setBrush(QColor("#F1D98A"))
        p.drawPolygon(QPolygonF([
            QPointF(0, -s * 0.26), QPointF(s * 0.052, -s * 0.30),
            QPointF(s * 0.036, -s * 0.365), QPointF(-s * 0.010, -s * 0.345),
            QPointF(-s * 0.038, -s * 0.295)]))
        p.setPen(QPen(QColor(255, 255, 255, 210), 1.2))
        p.drawLine(QPointF(-s * 0.004, -s * 0.285), QPointF(s * 0.016, -s * 0.335))
        p.setPen(QPen(QColor(255, 244, 200, 180), 1.0))
        p.drawArc(QRectF(-s * 0.075, -s * 0.415, s * 0.15, s * 0.15), 30 * 16, 120 * 16)
    p.restore()

    # ---------- 身体 ----------
    bodyp = QPainterPath()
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
    p.setPen(edge)
    p.setBrush(QBrush(bg))
    p.drawPath(bodyp)

    # 内部透光 + 气泡 + 底部阴影
    p.save()
    p.setClipPath(bodyp)
    ig = QRadialGradient(QPointF(cx - s * 0.06, base - s * 0.16), s * 0.24)
    wc = QColor(light); wc.setAlpha(150)
    ig.setColorAt(0, wc)
    ig.setColorAt(1, QColor(255, 255, 255, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(ig))
    p.drawEllipse(QRectF(cx - s * 0.30, base - s * 0.40, s * 0.60, s * 0.42))
    p.setBrush(QColor(255, 255, 255, 90))
    for dx, dy, r in ((0.10, 0.40, 0.020), (-0.09, 0.52, 0.014), (0.03, 0.62, 0.011),
                      (-0.14, 0.36, 0.009), (0.15, 0.55, 0.008)):
        p.drawEllipse(QPointF(cx + dx * s, top + dy * s), r * s, r * s)
    sg = QLinearGradient(0, base - s * 0.10, 0, base)
    sg.setColorAt(0, QColor(0, 0, 0, 0))
    sg.setColorAt(1, QColor(0, 0, 0, 40))
    p.setBrush(QBrush(sg))
    p.drawRect(QRectF(cx - s * 0.30, base - s * 0.10, s * 0.60, s * 0.12))
    p.restore()

    # 高光 + 边缘光
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 150))
    p.drawEllipse(QRectF(cx - s * 0.185, top + s * 0.075, s * 0.115, s * 0.075))
    p.setBrush(QColor(255, 255, 255, 220))
    p.drawEllipse(QPointF(cx - s * 0.155, top + s * 0.095), s * 0.019, s * 0.014)
    p.setBrush(QColor(255, 255, 255, 80))
    p.drawEllipse(QRectF(cx + s * 0.10, top + s * 0.28, s * 0.055, s * 0.11))
    p.setPen(QPen(QColor(255, 255, 255, 120), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(cx - s * 0.20, base - s * 0.28, s * 0.40, s * 0.28), 300 * 16, 90 * 16)

    # ---------- 表情 ----------
    ey = top + s * 0.36
    mood = cfg["mood"]

    def blush(alpha=62):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 150, 150, alpha))
        for sx in (-1, 1):
            p.drawEllipse(QPointF(cx + sx * s * 0.135, ey + s * 0.045), s * 0.030, s * 0.017)

    if mood == "calm":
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
        blush(58)
        for sx in (-1, 1):
            ex = cx + sx * s * 0.080
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FBFDFB"))
            p.drawEllipse(QRectF(ex - s * 0.040, ey - s * 0.032, s * 0.080, s * 0.056))
            p.setBrush(QColor("#22312A"))
            p.drawEllipse(QPointF(ex + sx * s * 0.004, ey + s * 0.002), s * 0.022, s * 0.026)
            eye_path = QPainterPath()
            eye_path.addEllipse(QRectF(ex - s * 0.040, ey - s * 0.032, s * 0.080, s * 0.056))
            p.save()
            p.setClipPath(eye_path)
            p.setBrush(QColor(body))
            p.drawRect(QRectF(ex - s * 0.046, ey - s * 0.056, s * 0.092, s * 0.042))
            p.restore()
            p.setPen(QPen(QColor("#22312A"), max(1.4, s * 0.012), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(ex - s * 0.040, ey - s * 0.014), QPointF(ex + s * 0.040, ey - s * 0.012))
            p.drawLine(QPointF(ex - sx * s * 0.044, ey - s * 0.060),
                       QPointF(ex + sx * s * 0.030, ey - s * 0.048))
        p.setPen(QPen(QColor("#22312A"), max(1.5, s * 0.012), Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - s * 0.030, ey + s * 0.052, s * 0.078, s * 0.046), 200 * 16, 110 * 16)

    else:  # proud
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

    # ---------- 帽子 ----------
    hat = cfg["hat"]
    if hat == "sprout":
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
    elif hat == "straw":
        p.setPen(QPen(OUT, max(1.2, s * 0.011)))
        p.setBrush(QColor("#E3C27C"))
        brim = QPainterPath()
        brim.moveTo(tipx - s * 0.30, top - s * 0.005)
        brim.cubicTo(tipx - s * 0.30, top - s * 0.075, tipx + s * 0.30, top - s * 0.075,
                     tipx + s * 0.30, top - s * 0.005)
        brim.cubicTo(tipx + s * 0.30, top + s * 0.055, tipx - s * 0.30, top + s * 0.055,
                     tipx - s * 0.30, top - s * 0.005)
        brim.closeSubpath()
        p.drawPath(brim)
        p.setBrush(QColor("#D9B268"))
        cone = QPainterPath()
        cone.moveTo(tipx - s * 0.145, top - s * 0.045)
        cone.cubicTo(tipx - s * 0.115, top - s * 0.18, tipx + s * 0.105, top - s * 0.18,
                     tipx + s * 0.145, top - s * 0.045)
        cone.closeSubpath()
        p.drawPath(cone)
        p.setPen(QPen(QColor(150, 110, 60, 120), 1.0))
        for k in range(5):
            y0 = top - s * (0.06 + k * 0.022)
            p.drawLine(QPointF(tipx - s * (0.24 - k * 0.02), y0 + s * 0.012),
                       QPointF(tipx + s * (0.24 - k * 0.02), y0 + s * 0.012))
        p.setPen(QPen(OUT, max(1.0, s * 0.009)))
        p.setBrush(QColor("#B23A5B"))
        p.drawRoundedRect(QRectF(tipx - s * 0.148, top - s * 0.075, s * 0.296, s * 0.036),
                          s * 0.010, s * 0.010)
    elif hat == "helm":
        p.setPen(QPen(OUT, max(1.2, s * 0.011)))
        hg2 = QLinearGradient(0, top - s * 0.17, 0, top - s * 0.01)
        hg2.setColorAt(0, QColor("#DCE4EA"))
        hg2.setColorAt(0.6, QColor("#A9B6BE"))
        hg2.setColorAt(1, QColor("#7D8A92"))
        p.setBrush(QBrush(hg2))
        helm = QPainterPath()
        helm.moveTo(tipx - s * 0.205, top + s * 0.010)
        helm.cubicTo(tipx - s * 0.215, top - s * 0.145, tipx + s * 0.215, top - s * 0.145,
                     tipx + s * 0.205, top + s * 0.010)
        helm.lineTo(tipx + s * 0.195, top + s * 0.048)
        helm.lineTo(tipx - s * 0.195, top + s * 0.048)
        helm.closeSubpath()
        p.drawPath(helm)
        p.setBrush(QColor("#9AA7AF"))
        p.drawRoundedRect(QRectF(tipx - s * 0.028, top - s * 0.045, s * 0.056, s * 0.105),
                          s * 0.008, s * 0.008)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#6E7A82"))
        for dx in (-0.16, -0.10, 0.10, 0.16):
            p.drawEllipse(QPointF(tipx + dx * s, top - s * 0.075), s * 0.012, s * 0.012)
        p.setPen(QPen(QColor(120, 30, 40), max(1.0, s * 0.008)))
        p.setBrush(QColor("#C9637E"))
        p.drawEllipse(QPointF(tipx, top - s * 0.165), s * 0.026, s * 0.022)
    else:
        p.setPen(QPen(QColor(140, 110, 30), max(1.1, s * 0.009)))
        p.setBrush(QColor("#F5D97A"))
        cw = s * 0.25
        crown = QPolygonF([
            QPointF(tipx - cw / 2, top + s * 0.012),
            QPointF(tipx - cw / 2, top - s * 0.088),
            QPointF(tipx - cw / 4, top - s * 0.032),
            QPointF(tipx, top - s * 0.105),
            QPointF(tipx + cw / 4, top - s * 0.032),
            QPointF(tipx + cw / 2, top - s * 0.088),
            QPointF(tipx + cw / 2, top + s * 0.012)])
        p.drawPolygon(crown)
        p.setPen(QPen(QColor(220, 180, 90), 1.0))
        p.setBrush(QColor("#E2725B"))
        p.drawEllipse(QPointF(tipx, top - s * 0.038), s * 0.016, s * 0.016)
        p.setBrush(QColor("#7FB6E8"))
        p.drawEllipse(QPointF(tipx - cw / 2 + s * 0.02, top - s * 0.012), s * 0.010, s * 0.010)
        p.drawEllipse(QPointF(tipx + cw / 2 - s * 0.02, top - s * 0.012), s * 0.010, s * 0.010)
        p.setPen(QPen(QColor(255, 244, 200, 200), 1.2))
        for dx, dy, r in ((-0.17, 0.16, 0.020), (0.19, 0.22, 0.014)):
            p.drawLine(QPointF(cx + dx * s - r * s, top + dy * s),
                       QPointF(cx + dx * s + r * s, top + dy * s))
            p.drawLine(QPointF(cx + dx * s, top + dy * s - r * s),
                       QPointF(cx + dx * s, top + dy * s + r * s))

    p.restore()


class Slime(QWidget):
    """固定尺寸的史莱姆控件：set_level(序号, 主色) 切换外观。"""

    def __init__(self, size: int = 140, idx: int = 0, color: str = "#7FD1A2",
                 parent=None):
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, int(size * 1.02))
        self.cfg = slime_cfg(idx, color)

    def set_level(self, idx: int, color: str):
        self.cfg = slime_cfg(idx, color)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        draw_slime(p, QRectF(0, 0, self.width(), self.height()), self.cfg)
