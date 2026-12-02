# -*- coding: utf-8 -*-
"""
widgets.py - 可复用控件（对齐浮卡的 widgets.py 角色）
所有颜色从 theme.T 取，主题切换时由 app 调 set_tokens() 刷新。
"""
from __future__ import annotations

import math

from PySide6.QtCore import (Qt, QRectF, QPoint, QPointF, Signal, QEvent, QTimer,
                            QObject, QPropertyAnimation, Property, QEasingCurve,
                            QSize)
from PySide6.QtGui import (QGuiApplication, QColor, QIcon, QPainter, QPen, QBrush,
                           QFont, QPainterPath, QLinearGradient, QFontMetrics,
                           QPixmap, QPolygonF, QScrollEvent)
from PySide6.QtWidgets import (QFrame, QLabel, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QSizePolicy, QGraphicsDropShadowEffect, QLineEdit,
                               QProgressBar, QScrollArea, QScrollBar, QScroller,
                               QScrollerProperties)

import theme
from theme import LIGHT

T = dict(LIGHT)
# 视口钉的强引用：防止 Python 包装被回收后 eventFilter 失效。
_PINS = []


def set_tokens(t: dict):
    global T
    T = dict(t)


class ThinBar(QScrollBar):
    """4px 宽、把手固定 16px 的细滚动条（自绘）。

    为什么不用 QSS / pageStep：Qt 每次布局（resize、setWidget、内容变化）
    都会把 pageStep 重置成视口高度，把手长度随之变回视口比例（很长）；
    QSS 的 max-height 对把手长度无效。这里直接接管绘制：把手长度恒定，
    位置按 value 线性映射，和 Qt 的样式计算完全无关。
    """

    THUMB = 300         # 把手长度（逻辑像素）
    WIDTH = 4           # 滚动条宽度
    _THUMB_COLOR = QColor(0, 0, 0, 97)       # rgba(0,0,0,0.38)
    _THUMB_HOVER = QColor(0, 0, 0, 128)      # rgba(0,0,0,0.50)

    def __init__(self, parent=None):
        super().__init__(Qt.Vertical, parent)
        self.setFixedWidth(self.WIDTH)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        # 清掉所有默认样式，避免 QSS/原生样式参与绘制
        self.setStyleSheet("QScrollBar{background:transparent;border:none;}")
        self._drag_off = None
        self._hover = False
        # 平滑跟随：滚动时把手渐进滑过去，而不是一格一格跳
        self._smooth = 0.0
        self._target = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._smooth_on = False

    # ---------- 平滑跟随 ----------
    def prime(self, value: int):
        """显示前先把内部位置对齐，避免第一下滚动从 0 开始滑。"""
        self._target = float(value)
        self._smooth = float(value)
        self._smooth_on = True
        self._timer.stop()

    def set_smooth(self, value: int):
        """外部（页面滚动）调用：记录目标值，由定时器缓动过去。"""
        self._target = float(value)
        if not self._smooth_on:
            self.prime(value)
            self.update()
            return
        self._timer.start()
        self.update()

    def _tick(self):
        diff = self._target - self._smooth
        if abs(diff) <= 0.5:
            self._smooth = self._target
            self._timer.stop()
        else:
            self._smooth += diff * 0.30
        self.update()

    # ---------- 几何 ----------
    def _scrollable(self) -> bool:
        return self.maximum() > self.minimum()

    def _span(self) -> float:
        return max(1.0, float(self.height() - self.THUMB))

    def _thumb_top(self) -> float:
        total = self.maximum() - self.minimum()
        if total <= 0:
            return 0.0
        cur = self._smooth if self._smooth_on else self.value()
        frac = (cur - self.minimum()) / total
        return self._span() * max(0.0, min(1.0, frac))

    def _thumb_rect(self) -> QRectF:
        return QRectF(0, self._thumb_top(), self.WIDTH, float(self.THUMB))

    def _value_at(self, center_y: float) -> int:
        total = self.maximum() - self.minimum()
        frac = (center_y - self.THUMB / 2.0) / self._span()
        frac = max(0.0, min(1.0, frac))
        return int(round(self.minimum() + total * frac))

    # ---------- 绘制 ----------
    def paintEvent(self, e):
        if not self._scrollable():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(self._THUMB_HOVER if self._hover else self._THUMB_COLOR)
        p.drawRoundedRect(self._thumb_rect(), self.WIDTH / 2, self.WIDTH / 2)

    # ---------- 交互（4px 太窄，默认滑块命中区不对，自己算） ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._scrollable():
            pos = e.position()
            if self._thumb_rect().contains(pos):
                self._drag_off = pos.y() - self._thumb_top()
            else:
                self._drag_off = self.THUMB / 2.0
                self.setValue(self._value_at(pos.y()))
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._drag_off is not None:
            self.setValue(self._value_at(e.position().y() - self._drag_off + self.THUMB / 2.0))
            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._drag_off is not None:
            self._drag_off = None
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)


class _BouncePin(QObject):
    """最后一道保险：把视口 / 内容钉回滚动条对应的位置。

    _OvershootGuard 拦的是 QScrollEvent；但 QScroller 的某些平台实现会绕开
    事件，直接把 QScrollArea 的 viewport 移出去再弹回来（这就是“回弹”）。
    这里不猜它走哪条路径，也不开定时器（33ms 轮询会让滑动发涩）：

      1. 视口一收到 Move / Paint，就检查是否离开原位，离开就立刻 move 回去；
      2. 内容控件的位置永远应该等于 (-h, -v)，不一致就拉回；
      3. 正常滚动时这两个条件本来就不成立，所以只是两次整数比较，没有额外开销。

    在 Paint 前再查一次，保证回弹位移连一帧都画不出来。
    """

    def __init__(self, area: QScrollArea):
        super().__init__(area)
        self._area = area
        self._vp = area.viewport()
        if self._vp is None:
            return
        self._home = self._vp.pos()
        self._content = None
        self._busy = False
        self._vp.installEventFilter(self)
        self._sync_content()          # 挂上当前内容控件（没有就等下次）

    # ---------- 视口 ----------
    def _sync_viewport(self):
        if self._busy:
            return
        try:
            if self._vp.pos() != self._home:
                self._busy = True
                try:
                    self._vp.move(self._home)
                finally:
                    self._busy = False
        except RuntimeError:
            pass

    # ---------- 内容 ----------
    def _sync_content(self):
        try:
            w = self._area.widget()
        except RuntimeError:
            return
        if w is not self._content:
            if self._content is not None:
                try:
                    self._content.removeEventFilter(self)
                except RuntimeError:
                    pass
            self._content = w
            if w is not None:
                w.installEventFilter(self)
        if w is None or self._busy:
            return
        try:
            target = QPoint(-self._area.horizontalScrollBar().value(),
                            -self._area.verticalScrollBar().value())
            if w.pos() != target:
                self._busy = True
                try:
                    w.move(target)
                finally:
                    self._busy = False
        except RuntimeError:
            pass

    def eventFilter(self, obj, ev):
        t = ev.type()
        if obj is self._vp:
            if t == QEvent.Type.Move or t == QEvent.Type.Paint:
                self._sync_viewport()
        elif obj is self._content:
            if t == QEvent.Type.Move or t == QEvent.Type.Paint:
                self._sync_content()
        return False


class _OvershootGuard(QObject):
    """完全接管 QScrollEvent，从根上消灭边缘回弹。

    Qt 的 QAbstractScrollArea 收到 QScrollEvent 时会按 overshootDistance
    执行 `viewport()->move(...)`（qabstractscrollarea.cpp，QEvent::Scroll
    分支），这就是拖到顶/底时整页被拖出去再弹回来的“回弹”。部分 Android
    机型上 OvershootAlwaysOff 不生效，所以这里不再依赖任何策略：

      1. 所有 Scroll 事件都在到达 Qt 之前被吃掉；
      2. contentPos 自己限幅到 [minimum, maximum] 后写给滚动条；
      3. 视口一步都不会移动，回弹动画没有入场机会。
    """

    def __init__(self, area: QScrollArea):
        super().__init__(area)
        self._area = area
        self._vp = area.viewport()
        if self._vp is None:
            return
        # 双保险：area 和 viewport 都装 filter
        area.installEventFilter(self)
        self._vp.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Type.Scroll and isinstance(ev, QScrollEvent):
            try:
                hbar = self._area.horizontalScrollBar()
                vbar = self._area.verticalScrollBar()
                cp = ev.contentPos()
                if hbar is not None:
                    hbar.setValue(max(hbar.minimum(),
                                      min(hbar.maximum(), int(cp.x()))))
                if vbar is not None:
                    vbar.setValue(max(vbar.minimum(),
                                      min(vbar.maximum(), int(cp.y()))))
            except RuntimeError:
                return False
            # 吃掉事件：Qt 不会再按 overshootDistance 移动视口
            return True
        return False


def enable_touch_scroll(area: QScrollArea) -> None:
    """让 QScrollArea 支持手指拖动滚动。

    桌面端有滚轮，QScrollArea 不装 QScroller 也能滚；Android 上没有滚轮，
    不显式抓 TouchGesture 的话页面完全拖不动。
    """
    vp = area.viewport()
    if vp is None or vp.property("froglogTouchScroll"):
        return
    vp.setProperty("froglogTouchScroll", True)
    QScroller.grabGesture(vp, QScroller.ScrollerGestureType.TouchGesture)
    # 双保险：先拦 QScrollEvent（正常路径），再钉视口/内容（QScroller 绕开事件时）。
    # 两者都不开定时器，不参与逐帧轮询，不会像旧实现那样把滑动拖涩。
    _PINS.append(_OvershootGuard(area))
    _PINS.append(_BouncePin(area))

    scroller = QScroller.scroller(vp)
    props = scroller.scrollerProperties()
    metric = QScrollerProperties.ScrollMetric
    policy = QScrollerProperties.OvershootPolicy.OvershootAlwaysOff
    # 边缘不回弹，避免顶部卡片在松手后反复上下跳动。
    props.setScrollMetric(metric.VerticalOvershootPolicy, policy)
    props.setScrollMetric(metric.HorizontalOvershootPolicy, policy)
    # 部分 Android 版本忽略 policy，仍按默认距离做边缘动画；距离、时间、阻力也一起清零。
    props.setScrollMetric(metric.OvershootDragDistanceFactor, 0.0)
    props.setScrollMetric(metric.OvershootScrollDistanceFactor, 0.0)
    try:
        props.setScrollMetric(metric.OvershootScrollTime, 0.0)
        props.setScrollMetric(metric.OvershootDragResistanceFactor, 1.0)
    except Exception:
        pass
    # 其余速度/减速一律用 Qt 默认值：之前自定义的减速和速度上限在部分安卓机上
    # 会和系统触摸节奏打架，表现为滑动一顿一顿。只保留必要的两项。
    props.setScrollMetric(metric.MousePressEventDelay, 0.0)
    try:
        props.setScrollMetric(metric.FrameRate,
                              QScrollerProperties.FrameRates.Fps60)
    except Exception:
        pass
    scroller.setScrollerProperties(props)


def enable_touch_scroll_deep(root: QWidget) -> None:
    """把 root 里所有 QScrollArea 都开启手指滚动（幂等）。"""
    areas = []
    if isinstance(root, QScrollArea):
        areas.append(root)
    areas.extend(root.findChildren(QScrollArea))
    for area in areas:
        enable_touch_scroll(area)


def _c(key: str, alpha: int | None = None) -> QColor:
    col = QColor(T[key])
    if alpha is not None:
        col.setAlpha(alpha)
    return col


# ---------------------------------------------------------------- 容器

class Card(QFrame):
    def __init__(self, flat=False, parent=None):
        super().__init__(parent)
        self.setObjectName("flatCard" if flat else "card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 14)
        self.body.setSpacing(8)


class ClickFrame(QFrame):
    clicked = Signal()

    # 位移超过这个阈值就视为滑动，不触发点击
    _DRAG_THRESHOLD = 8

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self._press_pos: QPoint | None = None
        self._press_time: float = 0.0

    def showEvent(self, e):
        super().showEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press_pos = e.position().toPoint()
            self._press_time = e.timestamp()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._press_pos is not None:
            pos = e.position().toPoint()
            drag = (pos - self._press_pos).manhattanLength()
            inside = self.rect().contains(pos)
            # 只有位移很小 + 抬手在区域内才算点击；滑动过程中抬到按钮上也不会误触
            if drag <= self._DRAG_THRESHOLD and inside:
                self.clicked.emit()
        self._press_pos = None
        super().mouseReleaseEvent(e)

    def mouseMoveEvent(self, e):
        # 位移超过阈值就不再作为点击候选，避免拖动手指时最后抬手还误触发
        if self._press_pos is not None:
            drag = (e.position().toPoint() - self._press_pos).manhattanLength()
            if drag > self._DRAG_THRESHOLD:
                self._press_pos = None
                # 滑动过程中不要保留悬停/按下高亮
                self.setAttribute(Qt.WA_UnderMouse, False)
                self.update()
        super().mouseMoveEvent(e)


class SearchEntry(ClickFrame):
    """长得像输入框的搜索入口：点一下进入独立的搜索页。

    不在原地直接编辑，是为了让记忆页的列表始终完整可滚动；搜索页负责
    输入、历史、分组结果，返回后原页面状态不变。
    """

    def __init__(self, placeholder: str = "搜索卡包、卡组或卡片", parent=None):
        super().__init__(parent)
        self.setObjectName("searchEntry")
        self.setFixedHeight(44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet(
            f"QFrame#searchEntry{{background:{T['panel']};"
            f"border:1px solid {T['line']};border-radius:14px;}}"
            f"QFrame#searchEntry:hover{{border:1px solid {T['brand']};}}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 0, 13, 0)
        lay.setSpacing(9)

        icon = QLabel()
        icon.setPixmap(search_icon().pixmap(18, 18))
        icon.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay.addWidget(icon, 0, Qt.AlignVCenter)

        hint = QLabel(placeholder)
        hint.setStyleSheet(f"color:{T['ink3']};font-size:14.5px;")
        hint.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay.addWidget(hint, 1)


def search_icon() -> QIcon:
    """放大镜图标：搜索入口和搜索页输入框共用，颜色跟随主题。"""
    pm = QPixmap(32, 32)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(T["ink3"]), 1.7, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(7.2, 7.2), 4.6, 4.6)
    p.drawLine(QPointF(10.7, 10.7), QPointF(13.6, 13.6))
    p.end()
    return QIcon(pm)


class ListRow(ClickFrame):
    """一行：类型徽标 + 标题 + 副标题 + 右箭头。"""

    def __init__(self, badge: str, badge_kind: str, title: str, sub: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 11, 13, 11)
        lay.setSpacing(11)
        lay.addWidget(TypeBadge(badge, badge_kind))
        col = QVBoxLayout()
        col.setSpacing(3)
        t = QLabel(title)
        t.setObjectName("h3")
        t.setWordWrap(True)
        s = QLabel(sub)
        s.setObjectName("sub")
        col.addWidget(t)
        col.addWidget(s)
        lay.addLayout(col, 1)
        chev = QLabel("›")
        chev.setStyleSheet(f"color:{T['ink3']};font-size:19px;")
        lay.addWidget(chev)


class TypeBadge(QLabel):
    COLORS = {
        "qa":     ("问", "green"),
        "single": ("单", "blue"),
        "multi":  ("多", "accent"),
    }

    def __init__(self, text: str, kind: str, parent=None):
        super().__init__(text, parent)
        self._kind = None
        self.setFixedSize(22, 22)
        self.setAlignment(Qt.AlignCenter)
        self.set_kind(text, kind)

    def set_kind(self, text: str, kind: str):
        if text != self.text():
            self.setText(text)
        if kind == self._kind:
            return
        self._kind = kind
        key = {"qa": "green", "single": "blue", "multi": "accent"}.get(kind, "ink2")
        soft = {"qa": "green_soft", "single": "blue_soft", "multi": "accent_soft"}.get(kind, "paper2")
        self.setStyleSheet(
            f"background:{T[soft]};color:{T[key]};border-radius:7px;"
            f"font-size:12px;font-weight:700;"
        )


class Pill(QLabel):
    def __init__(self, text: str, kind: str = "plain", parent=None):
        super().__init__(text, parent)
        self._kind = None
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.set_kind(kind)

    def set_kind(self, kind: str = "plain"):
        if kind == self._kind:
            return
        self._kind = kind
        fg, bg = {
            "plain":  (T["ink2"], T["paper2"]),
            "brand":  (T["brand"], T["brand_soft"]),
            "accent": (T["accent"], T["accent_soft"]),
            "green":  (T["green"], T["green_soft"]),
            "red":    (T["red"], T["red_soft"]),
        }.get(kind, (T["ink2"], T["paper2"]))
        self.setStyleSheet(
            f"background:{bg};color:{fg};border-radius:9px;padding:3px 8px;"
            f"font-size:12px;font-weight:600;"
        )


class HeroCard(QFrame):
    """今日页主卡（渐变）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("hero")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(22, 20, 22, 20)
        self.body.setSpacing(6)


class HLine(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("line")
        self.setFixedHeight(1)


class AccentBar(QWidget):
    """小节标题前的小竖条：圆角主题色，给标题一个利落的锚点。"""

    def __init__(self, height: int = 12, width: int = 3, parent=None):
        super().__init__(parent)
        self.setFixedSize(width, height)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["brand"]))
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()),
                          self.width() / 2, self.width() / 2)


# ---------------------------------------------------------------- 按钮

class IconButton(QPushButton):
    def __init__(self, glyph: str, size=40, parent=None):
        super().__init__(glyph, parent)
        self.setObjectName("iconBtn")
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)


class BackButton(QPushButton):
    """返回：只有一个「<」箭头（圆头笔画），没有横杆、没有底色、悬停不变色。"""

    def __init__(self, size: int = 36, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(size, size)
        self.setStyleSheet("QPushButton{background:transparent;border:none;}")
        self._stroke = max(2.4, size * 0.085)      # 36px → 3.1px
        self._span = size * 0.30
        self.light = False

    def set_light(self, light: bool):
        self.light = bool(light)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor("#FFFDF8" if self.light else T["ink"]), self._stroke)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        cx, cy = self.width() / 2, self.height() / 2
        head = self._span                      # 两翼的长度
        tip_x = cx - head * 0.55               # 让整个箭头在按钮里居中
        path = QPainterPath()
        path.moveTo(tip_x + head, cy - head)   # 上翼
        path.lineTo(tip_x, cy)
        path.lineTo(tip_x + head, cy + head)   # 下翼
        p.drawPath(path)


class PlusButton(QPushButton):
    """无方框的加号：透明底、无描边，只有圆头笔画的 +（与 BackButton 同一套语言）。"""

    def __init__(self, size: int = 32, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(size, size)
        self.setStyleSheet("QPushButton{background:transparent;border:none;}")
        self._stroke = max(2.0, size * 0.075)
        self._span = size * 0.22               # 32px → 笔画总宽约 14px，比之前小一号

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(T["ink"]), self._stroke)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        cx, cy = self.width() / 2, self.height() / 2
        s = self._span
        p.drawLine(QPointF(cx - s, cy), QPointF(cx + s, cy))
        p.drawLine(QPointF(cx, cy - s), QPointF(cx, cy + s))


class Chip(QPushButton):
    def __init__(self, text: str, on=False, parent=None):
        super().__init__(text, parent)
        self.setObjectName("chip")
        self.setCursor(Qt.PointingHandCursor)
        self.set_on(on)

    def set_on(self, on: bool):
        self.setProperty("on", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class PrimaryButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("primary")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(44)


class GhostButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("ghost")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(40)


class ElideLabel(QLabel):
    """单行超出用 … 截断：有空间时完整显示，空间不够才省略，且不会被挤没。"""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._full = text or ""
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.setMinimumWidth(1)
        self._apply()

    def setText(self, text: str):
        self._full = text or ""
        self.updateGeometry()
        self._apply()

    def fullText(self) -> str:
        return self._full

    def sizeHint(self):
        return QFontMetrics(self.font()).size(Qt.TextSingleLine, self._full)

    def minimumSizeHint(self):
        # 允许被压缩到极窄（此时显示 …），而不是把整行撑宽
        fm = QFontMetrics(self.font())
        return QSize(1, fm.height() + 2)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._apply()

    def _apply(self):
        fm = QFontMetrics(self.font())
        QLabel.setText(self, fm.elidedText(self._full, Qt.ElideRight, max(1, self.width())))


class ThemeDot(QWidget):
    """主题色点：Anki 主题用渐变圆点，其余用空心/实心圆环。"""

    def __init__(self, tokens: dict, size: int = 20, selected: bool = False,
                 dot=None, parent=None):
        super().__init__(parent)
        self.tokens = tokens
        self.selected = selected
        self.dot = dot
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(1, 1, -1, -1)
        if self.dot:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0, QColor(self.dot[0]))
            g.setColorAt(1, QColor(self.dot[1]))
            p.setPen(QPen(QColor(255, 255, 255, 235), 1.5))
            p.setBrush(g)
            p.drawEllipse(r)
            return
        ring = self.tokens.get("brand" if self.selected else "line", "#BBB")
        p.setPen(QPen(QColor(ring), 1.5))
        p.setBrush(QColor(self.tokens.get("panel", self.tokens.get("paper", "#FFF"))))
        p.drawEllipse(r)
        if self.selected:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.tokens.get("brand", "#333")))
            p.drawEllipse(r.adjusted(5, 5, -5, -5))


class ThemeChip(ClickFrame if "ClickFrame" in globals() else QWidget):
    """主题选项：色点 + 名称 + 选中态。"""

    clicked = Signal(str)

    def __init__(self, tid: str, name: str, tokens: dict, selected: bool = False,
                 dot=None, parent=None):
        super().__init__(parent)
        self.tid = tid
        self.setObjectName("themeChip")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(46)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 12, 6)
        lay.setSpacing(9)
        lay.addWidget(ThemeDot(tokens, 20, selected=selected, dot=dot),
                      0, Qt.AlignVCenter)
        lb = ElideLabel(name)
        lb.setStyleSheet(
            f"font-size:13.5px;font-weight:600;color:"
            f"{(tokens.get('brand') if selected else tokens.get('ink'))};")
        lay.addWidget(lb, 1)
        border = tokens.get("brand") if selected else tokens.get("line")
        bg = tokens.get("brand_soft") if selected else tokens.get("panel")
        self.setStyleSheet(
            f"QWidget#themeChip{{background:{bg};border:1px solid {border};"
            f"border-radius:12px;}}")

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.tid)
        super().mouseReleaseEvent(e)


def paint_frog(p: QPainter, x: float, y: float, s: float,
               body: str, belly: str, eye: str = "#FFFDF8",
               pupil: str = "#211B1C", smile: str = "#211B1C"):
    """平涂青蛙：两个眼包 + 笑嘴 + 奶油肚皮。用于 dock/色带/空状态。"""
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(body))
    p.drawEllipse(QRectF(x, y + s * 0.26, s, s * 0.74))
    p.setBrush(QColor(belly))
    p.drawEllipse(QRectF(x + s * 0.17, y + s * 0.46, s * 0.66, s * 0.44))
    p.setBrush(QColor(body))
    p.drawEllipse(QRectF(x + s * 0.06, y + s * 0.05, s * 0.38, s * 0.38))
    p.drawEllipse(QRectF(x + s * 0.56, y + s * 0.05, s * 0.38, s * 0.38))
    p.setBrush(QColor(eye))
    p.drawEllipse(QRectF(x + s * 0.13, y + s * 0.12, s * 0.24, s * 0.24))
    p.drawEllipse(QRectF(x + s * 0.63, y + s * 0.12, s * 0.24, s * 0.24))
    p.setBrush(QColor(pupil))
    p.drawEllipse(QRectF(x + s * 0.20, y + s * 0.19, s * 0.11, s * 0.13))
    p.drawEllipse(QRectF(x + s * 0.70, y + s * 0.19, s * 0.11, s * 0.13))
    pen = QPen(QColor(smile), max(1.2, s * 0.055), Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(x + s * 0.24, y + s * 0.42, s * 0.52, s * 0.32), 200 * 16, 140 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#F2C14E"))
    p.setOpacity(0.85)
    p.drawEllipse(QRectF(x + s * 0.06, y + s * 0.52, s * 0.14, s * 0.10))
    p.drawEllipse(QRectF(x + s * 0.80, y + s * 0.52, s * 0.14, s * 0.10))
    p.setOpacity(1.0)


class FrogMascot(QWidget):
    """青蛙吉祥物：band（奶油蛙，深色瞳孔）/ green（绿蛙，奶油肚皮）/ cream。"""

    def __init__(self, size: int = 44, kind: str = "green", parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = min(self.width(), self.height())
        x = (self.width() - s) / 2
        y = (self.height() - s) / 2
        if self.kind == "band":
            body, belly, eye, pupil, smile = "#F2C14E", "#FFE9BD", "#FFFDF8", T["deep"], T["deep"]
        elif self.kind == "cream":
            body, belly, eye, pupil, smile = "#FFFDF8", "#F2C14E", "#FFFDF8", T["deep"], T["deep"]
        else:
            body, belly, eye, pupil, smile = "#2F7A4F", "#F2C14E", "#FFFDF8", T["ink"], T["ink"]
        paint_frog(p, x, y, s, body, belly, eye, pupil, smile)


class BandHeader(QFrame):
    """页面顶部：主题深色色带 + 和纸胶带 + 右侧文具；内容放在 self.lay。"""

    def __init__(self, stationery: str = "pencil", parent=None):
        super().__init__(parent)
        self.setObjectName("bandHeader")
        if isinstance(stationery, str):
            stationery = (stationery,)
        self.stationery = tuple(stationery)
        self.setFixedHeight(86)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(18, 6, 18, 8)
        self.lay.setSpacing(0)

    def paintEvent(self, e):
        from PySide6.QtGui import QColor, QPainter, QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(T["deep"]))
        # 手帐胶带：左上斜贴一小段
        p.save()
        p.translate(22, 7)
        p.rotate(-4)
        c = QColor(T["accent_soft"])
        c.setAlpha(205)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRect(QRectF(0, 0, 84, 13))
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        for i in range(0, 84, 8):
            p.drawLine(QPointF(i, 0), QPointF(i + 3, 13))
        p.restore()
        # 右侧文具：每页不同
        try:
            import random
            from stationery import draw_stationery
            n = len(self.stationery)
            # 固定种子：同一页每次打开位置一致，但看起来像随手丢在桌上
            rnd = random.Random(20261128)
            # 左侧标题/日期和右侧按钮不参与文具布局，绘制时必须主动避让。
            # 文具均匀分布在右侧装饰区；窄屏自动缩小，不能再压住日期文字。
            left = min(150, max(140, self.width() * 0.42))
            right = self.width() - 54
            slot = max(16, (right - left) / max(1, n))
            for i, kind in enumerate(self.stationery):
                box = 24 + rnd.randint(0, 22)
                box = min(box, max(16, slot * 0.82))
                cx = left + slot * (i + 0.5) + rnd.randint(-4, 4) * 0.4
                x = cx - box / 2
                y = 8 + rnd.randint(0, 44)             # 上下错开，最上/最下都留边
                draw_stationery(p, kind, QRectF(x, y, box, box),
                                T["ink"], T["paper"], rotate=rnd.randint(-30, 24))
        except Exception:
            pass


class Monster(QWidget):
    """怪物：双角、竖瞳、獠牙、舌头、斑点、肚皮、地面阴影。"""

    def __init__(self, size: int = 120, color: str = "#5B8FD4",
                 mood: str = "happy", parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size + 14)
        self.s = size
        self.color = color
        self.mood = mood

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.s
        cx, top = s / 2, 16
        dark = QColor(self.color).darker(118).name()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 26))
        p.drawEllipse(QRectF(s * 0.18, top + s * 0.80, s * 0.64, s * 0.12))

        body = QPainterPath()
        body.moveTo(cx, top + s * 0.05)
        body.cubicTo(cx + s * 0.42, top + s * 0.02, cx + s * 0.50, top + s * 0.36,
                     cx + s * 0.46, top + s * 0.58)
        body.cubicTo(cx + s * 0.42, top + s * 0.80, cx + s * 0.20, top + s * 0.86,
                     cx, top + s * 0.86)
        body.cubicTo(cx - s * 0.20, top + s * 0.86, cx - s * 0.42, top + s * 0.80,
                     cx - s * 0.46, top + s * 0.58)
        body.cubicTo(cx - s * 0.50, top + s * 0.36, cx - s * 0.42, top + s * 0.02,
                     cx, top + s * 0.05)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(dark))
        p.drawPolygon(QPolygonF([QPointF(cx - s * 0.30, top + s * 0.18),
                                 QPointF(cx - s * 0.46, top - s * 0.06),
                                 QPointF(cx - s * 0.12, top + s * 0.10)]))
        p.drawPolygon(QPolygonF([QPointF(cx + s * 0.30, top + s * 0.18),
                                 QPointF(cx + s * 0.46, top - s * 0.06),
                                 QPointF(cx + s * 0.12, top + s * 0.10)]))

        g = QLinearGradient(0, top, 0, top + s)
        g.setColorAt(0, QColor(self.color).lighter(118))
        g.setColorAt(1, QColor(self.color))
        p.setBrush(QBrush(g))
        p.drawPath(body)

        belly = QPainterPath()
        belly.moveTo(cx - s * 0.24, top + s * 0.62)
        belly.cubicTo(cx - s * 0.20, top + s * 0.40, cx + s * 0.20, top + s * 0.40,
                      cx + s * 0.24, top + s * 0.62)
        belly.cubicTo(cx + s * 0.16, top + s * 0.78, cx - s * 0.16, top + s * 0.78,
                      cx - s * 0.24, top + s * 0.62)
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawPath(belly)

        p.setBrush(QColor(dark))
        for dx, dy, r in ((-0.34, 0.42, 0.030), (0.35, 0.38, 0.024),
                          (-0.30, 0.60, 0.020), (0.31, 0.58, 0.028)):
            p.drawEllipse(QPointF(cx + dx * s, top + dy * s), r * s, r * s)

        # 腮红：更可爱的关键
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(232, 122, 154, 70))
        for bx in (-0.30, 0.30):
            p.drawEllipse(QPointF(cx + bx * s, top + s * 0.55), s * 0.075, s * 0.045)

        for ex in (-0.17, 0.17):
            p.setBrush(QColor("#FFFDF8"))
            p.drawEllipse(QPointF(cx + ex * s, top + s * 0.40), s * 0.120, s * 0.120)
            p.setBrush(QColor("#1E2A36"))
            p.drawEllipse(QPointF(cx + ex * s, top + s * 0.41), s * 0.062, s * 0.062)
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(cx + ex * s + s * 0.022, top + s * 0.38),
                          s * 0.022, s * 0.022)
            p.setBrush(QColor(255, 255, 255, 190))
            p.drawEllipse(QPointF(cx + ex * s - s * 0.018, top + s * 0.44),
                          s * 0.010, s * 0.010)

        mouth = QPainterPath()
        if self.mood == "sleep":
            mouth.moveTo(cx - s * 0.12, top + s * 0.64)
            mouth.quadTo(cx, top + s * 0.70, cx + s * 0.12, top + s * 0.64)
        else:
            mouth.moveTo(cx - s * 0.20, top + s * 0.60)
            mouth.quadTo(cx, top + s * 0.74, cx + s * 0.20, top + s * 0.60)
        p.setPen(QPen(QColor("#1E2A36"), s * 0.022, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(QColor("#7A2E33") if self.mood != "sleep" else Qt.NoBrush)
        p.drawPath(mouth)
        if self.mood != "sleep":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFFDF8"))
            p.drawPolygon(QPolygonF([QPointF(cx - s * 0.10, top + s * 0.63),
                                     QPointF(cx - s * 0.055, top + s * 0.72),
                                     QPointF(cx - s * 0.015, top + s * 0.64)]))
            p.drawPolygon(QPolygonF([QPointF(cx + s * 0.10, top + s * 0.63),
                                     QPointF(cx + s * 0.055, top + s * 0.72),
                                     QPointF(cx + s * 0.015, top + s * 0.64)]))
            p.setBrush(QColor("#E4665E"))
            p.drawEllipse(QPointF(cx, top + s * 0.705), s * 0.055, s * 0.030)


class ThemeCard(ClickFrame):
    """设置里的主题卡：不画青蛙，用「迷你页面」展示纸底 / 卡片 / 底栏和三个色点。

    渲染结果缓存成 QPixmap，滚动时只做一次贴图，避免每帧重画圆角、文字与裁剪。
    """

    def __init__(self, tid: str, info: dict, selected: bool = False, parent=None):
        super().__init__(parent)
        self.tid = tid
        self.info = info
        self.pal = info["tokens"]
        self.selected = selected
        self.setObjectName("themeCard")
        self.setFixedHeight(78)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("QFrame#themeCard{background:transparent;border:none;}")
        self._pm = None

    def set_selected(self, v: bool):
        self.selected = bool(v)
        self._pm = None
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._pm = None

    def _build_pm(self):
        dpr = self.devicePixelRatioF()
        pm = QPixmap(max(1, int(self.width() * dpr)),
                     max(1, int(self.height() * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        self._paint(p)
        p.end()
        self._pm = pm

    def paintEvent(self, e):
        if self._pm is None:
            self._build_pm()
        p = QPainter(self)
        p.drawPixmap(0, 0, self._pm)

    def _paint(self, p: QPainter):
        pal = self.pal
        r = QRectF(self.rect()).adjusted(1, 1, -3, -3)
        # 底色直接用这套主题的纸色，让每张卡本身就是一个「主题样品」
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal["page"]))
        p.drawRoundedRect(r, 13, 13)
        inner = r.adjusted(0, 0, 0, 0)

        # 迷你卡片：一块白卡 + 主题色标题条 + 灰色副标题线
        card = QRectF(inner.left() + 9, inner.top() + 23,
                      inner.width() - 18, 20)
        p.setPen(QPen(QColor(pal["line"]), 1))
        p.setBrush(QColor(pal["panel"]))
        p.drawRoundedRect(card, 6, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal["brand"]))
        p.drawRoundedRect(QRectF(card.left() + 6, card.top() + 5, 26, 4.5), 2.25, 2.25)
        p.setBrush(QColor(pal["ink3"]))
        p.drawRoundedRect(QRectF(card.left() + 6, card.top() + 12.5, 40, 2.6), 1.3, 1.3)

        # 迷你底栏：四个点，第一个是主题色胶囊（选中态）
        dock = QRectF(inner.left() + 9, inner.bottom() - 15,
                      inner.width() - 18, 10)
        p.setBrush(QColor(pal["paper2"]))
        p.drawRoundedRect(dock, 5, 5)
        slot = dock.width() / 4
        for i in range(4):
            cx = dock.left() + slot * i + slot / 2
            if i == 0:
                p.setBrush(QColor(pal["brand_soft"]))
                p.drawRoundedRect(QRectF(cx - 6, dock.top() + 2.2, 12, 5.6), 2.8, 2.8)
            else:
                p.setBrush(QColor(pal["ink3"]))
                p.drawEllipse(QPointF(cx, dock.center().y()), 1.4, 1.4)

        # 右上：三个色点（主题色 / 强调色 / 绿色），选中时换成勾选圆点
        top_y = inner.top() + 10
        if self.selected:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(pal["brand"]))
            p.drawEllipse(QPointF(inner.right() - 10, top_y), 7.0, 7.0)
            pen = QPen(QColor("#FFFDF8"), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(inner.right() - 13.0, top_y + 0.2)
            path.lineTo(inner.right() - 11.0, top_y + 2.4)
            path.lineTo(inner.right() - 7.0, top_y - 2.2)
            p.drawPath(path)
        else:
            p.setPen(Qt.NoPen)
            dx = inner.right() - 10
            for c in (pal["green"], pal["accent"], pal["brand"]):
                p.setBrush(QColor(c))
                p.drawEllipse(QPointF(dx, top_y), 3.0, 3.0)
                dx -= 9.5

        # 名称
        f = QFont(theme.FONT, 9)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(pal["brand"] if self.selected else pal["ink"]))
        p.drawText(QRectF(inner.left() + 9, inner.top() + 2, inner.width() - 52, 20),
                   Qt.AlignLeft | Qt.AlignVCenter, self.info["name"])

        # 外框：选中描该主题主色 2px，否则用略深一点的细线，保证在彩色底上也清楚
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(pal["brand"]) if self.selected
                      else QColor(pal["line"]).darker(112),
                      2.0 if self.selected else 1.0))
        p.drawRoundedRect(r, 13, 13)


class ProgressRing(QWidget):
    """奶油色圆环进度：今日完成数 / 今日总量。"""

    def __init__(self, frac: float = 0.0, label: str = "", cap: str = "今日",
                 size: int = 78, parent=None):
        super().__init__(parent)
        self.frac = max(0.0, min(1.0, float(frac)))
        self.label = label
        self.cap = cap
        self.setFixedSize(size, size)

    def set_value(self, frac: float, label: str | None = None):
        self.frac = max(0.0, min(1.0, float(frac)))
        if label is not None:
            self.label = label
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(5, 5, -5, -5)
        p.setPen(QPen(QColor(255, 253, 248, 60), 5))
        p.setBrush(Qt.NoBrush)
        p.drawArc(r, 0, 360 * 16)
        p.setPen(QPen(QColor(T["butter"]), 5, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(r, 90 * 16, -int(360 * 16 * self.frac))
        p.setPen(QColor("#FFFDF8"))
        f = QFont(theme.FONT, 11)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(0, 0, self.width(), self.height() - 6),
                   Qt.AlignCenter, self.label)
        p.setPen(QColor("#FFE9BD"))
        f2 = QFont(theme.FONT, theme.MIN_FONT_PT)
        p.setFont(f2)
        p.drawText(QRectF(0, self.height() - 24, self.width(), 16),
                   Qt.AlignCenter, self.cap)


class SyncCircle(QPushButton):
    """同步：奶油圆底 + 深色圆环 + 旋转箭头 + 未同步红点（参考旧版圆形同步图标）。"""

    def __init__(self, dirty: bool = False, size: int = 44, parent=None):
        super().__init__(parent)
        self.dirty = dirty
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("QPushButton{background:transparent;border:none;}")
        self.setToolTip("有未同步的修改，点一下同步" if dirty else "已同步，点一下再次同步")

    def set_dirty(self, dirty: bool):
        self.dirty = bool(dirty)
        self.setToolTip("有未同步的修改，点一下同步" if self.dirty else "已同步，点一下再次同步")
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFDF8"))
        p.drawEllipse(QRectF(1, 1, w - 2, h - 2))
        # 螺旋纹路
        path = QPainterPath()
        cx, cy = w / 2, h / 2
        for i in range(46):
            t = i / 45 * math.pi * 3.4
            rad = 1.8 + i * 0.30
            x = cx + math.cos(t) * rad
            y = cy + math.sin(t) * rad
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        p.setPen(QPen(QColor(T["deep"]), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        if self.dirty:
            p.setPen(QPen(QColor("#FFFDF8"), 1.5))
            p.setBrush(QColor(T["red"]))
            p.drawEllipse(QPointF(w - 9, 9), 4.2, 4.2)


class MoreButton(QPushButton):
    """细线灰色三点按钮：透明底，悬停浮一层浅色圆底（和「＋」图标同一套语言）。"""

    def __init__(self, size: int = 36, parent=None):
        super().__init__("", parent)
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setStyleSheet("background:transparent;border:none;")

    def enterEvent(self, e):
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        # 只保留奶油圆底和三点，不再画黑色圆边。
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFF3D6"))
        p.drawEllipse(QRectF(1, 1, w - 2, h - 2))
        p.setBrush(QColor(T["ink"]))
        for dx in (-6.6, 0.0, 6.6):
            p.drawEllipse(QPointF(cx + dx, cy), 2.0, 2.0)


class StackBars(QWidget):
    """堆叠柱状图。labels 与 series 段数对应，colors 为各段颜色。"""

    def __init__(self, labels: list[str], series: list[list[float]],
                 colors: list[str], height: int = 150, unit: str = "",
                 parent=None):
        super().__init__(parent)
        self.labels = labels or []
        self.series = series or []
        self.colors = colors or []
        self.unit = unit
        self.setFixedHeight(height)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        left, right, top, bottom = 30, 6, 10, 20
        plot_w = max(10, w - left - right)
        plot_h = max(10, h - top - bottom)
        n = len(self.labels)
        if n == 0:
            return
        totals = [sum(seg[i] for seg in self.series) for i in range(n)] if self.series             else [0] * n
        mx = max(totals) or 1
        # 取整刻度
        step = 10 ** max(0, len(str(int(mx))) - 1)
        top_val = max(step, int((mx + step - 1) // step * step))
        # 网格
        p.setPen(QPen(QColor(T["line"]), 1, Qt.DotLine))
        p.setFont(QFont(theme.FONT, theme.MIN_FONT_PT))
        for k in range(4):
            y = top + plot_h * k / 3
            p.setPen(QPen(QColor(T["line"]), 1, Qt.DotLine))
            p.drawLine(QPointF(left, y), QPointF(left + plot_w, y))
            p.setPen(QColor(T["ink3"]))
            p.drawText(QRectF(0, y - 8, left - 5, 16),
                       Qt.AlignRight | Qt.AlignVCenter,
                       str(int(top_val * (3 - k) / 3)))
        # 柱
        slot = plot_w / n
        bw = max(3.0, slot * 0.58)
        for i in range(n):
            x = left + slot * i + (slot - bw) / 2
            y = top + plot_h
            for si, seg in enumerate(self.series):
                v = seg[i]
                if v <= 0:
                    continue
                hh = plot_h * v / top_val
                r = QRectF(x, y - hh, bw, hh)
                p.setBrush(QColor(self.colors[si] if si < len(self.colors)
                                  else T["brand"]))
                p.setPen(Qt.NoPen)
                p.drawRect(r)
                y -= hh
        # x 轴标签
        p.setPen(QColor(T["ink3"]))
        p.setFont(QFont(theme.FONT, theme.MIN_FONT_PT))
        every = max(1, n // 6)
        for i in range(0, n, every):
            x = left + slot * i + slot / 2
            p.drawText(QRectF(x - 24, h - bottom + 2, 48, 16),
                       Qt.AlignHCenter | Qt.AlignTop, self.labels[i])


class SparkBars(QWidget):
    """迷你堆叠柱：无坐标轴，柱顶圆角，适合放卡片里。"""

    def __init__(self, series: list[list[float]], colors: list[str],
                 height: int = 86, parent=None):
        super().__init__(parent)
        self.series = series or []
        self.colors = colors or []
        self.setFixedHeight(height)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = len(self.series[0]) if self.series else 0
        if n == 0:
            return
        totals = [sum(seg[i] for seg in self.series) for i in range(n)]
        mx = max(totals) or 1
        slot = w / n
        bw = max(2.0, slot * 0.58)
        base = h - 1
        for i in range(n):
            x = slot * i + (slot - bw) / 2
            y = base
            for si, seg in enumerate(self.series):
                v = seg[i]
                if v <= 0:
                    continue
                hh = (h - 6) * v / mx
                r = QRectF(x, y - hh, bw, hh)
                p.setBrush(QColor(self.colors[si] if si < len(self.colors)
                                  else T["brand"]))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(r, min(3.0, bw / 2), min(3.0, bw / 2))
                y -= hh


class StackBar(QWidget):
    """单条 100% 堆叠条（分布用）。"""

    def __init__(self, parts: list[tuple[str, float, str]], height: int = 14,
                 parent=None):
        super().__init__(parent)
        self.parts = parts
        self.setFixedHeight(height)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        total = sum(v for _, v, _ in self.parts) or 1
        x = 0.0
        for _, v, color in self.parts:
            seg = w * v / total
            if seg <= 0:
                continue
            p.setBrush(QColor(color))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(x, 0, max(1.0, seg - 1), h))
            x += seg


class Sheet(QWidget):
    """页面内底部弹层（非模态）：半透明遮罩 + 圆角面板。

    rows 模式：[(文字, 回调), ...]；on_text 模式：一个输入框 + 确定。
    点遮罩 / 取消 / Esc 关闭，不进模态对话框。
    """

    def __init__(self, host, title: str, rows=None, on_text=None,
                 placeholder: str = "名称", parent_hint: str = "", initial: str = "",
                 center: bool = False):
        super().__init__(host.window() if host is not None else None)
        self._host = host.window() if host is not None else self
        self._rows = list(rows or [])
        self._on_text = on_text
        self._edit = None
        self.setObjectName("sheetLayer")
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setFocusPolicy(Qt.StrongFocus)

        panel_w = min(420, max(280, self._host.width() - 24))
        v = QVBoxLayout(self)
        v.setContentsMargins((self._host.width() - panel_w) // 2, 0,
                             (self._host.width() - panel_w) // 2, 0)
        v.addStretch(1)

        self.panel = QFrame()
        self.panel.setObjectName("sheetPanel")
        self.panel.setStyleSheet(
            f"QFrame#sheetPanel{{background:{T['paper']};border:none;"
            f"border-top-left-radius:22px;border-top-right-radius:22px;"
            f"border-bottom-left-radius:0;border-bottom-right-radius:0;}}")
        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(18, 14, 18, 16)
        pl.setSpacing(6)

        lab = QLabel(title)
        lab.setStyleSheet(
            f"background:transparent;font-size:17px;"
            f"font-weight:700;color:{T['ink']};")
        pl.addWidget(lab)
        if parent_hint:
            sub = QLabel(parent_hint)
            sub.setStyleSheet(f"background:transparent;font-size:12px;color:{T['ink3']};")
            pl.addWidget(sub)
        pl.addSpacing(4)

        if self._on_text is not None:
            self._edit = QLineEdit()
            self._edit.setPlaceholderText(placeholder)
            if initial:
                self._edit.setText(initial)
                self._edit.selectAll()
            self._edit.setFixedHeight(42)
            self._edit.setStyleSheet(
                f"QLineEdit{{background:{T['panel']};border:none;border-radius:12px;"
                f"padding:0 12px;font-size:15px;color:{T['ink']};}}")
            self._edit.returnPressed.connect(self._submit_text)
            pl.addWidget(self._edit)
            ok = QPushButton("确定")
            ok.setCursor(Qt.PointingHandCursor)
            ok.setFixedHeight(44)
            ok.setStyleSheet(
                f"QPushButton{{background:{T['brand']};color:#FFFDF8;border:none;"
                f"border-radius:13px;font-size:15px;font-weight:700;}}")
            ok.clicked.connect(self._submit_text)
            pl.addWidget(ok)
        else:
            for text, fn in self._rows:
                b = QPushButton(text)
                b.setCursor(Qt.PointingHandCursor)
                b.setFixedHeight(46)
                b.setStyleSheet(
                    f"QPushButton{{background:transparent;border:none;"
                    f"text-align:{'center' if center else 'left'};"
                    f"padding:0 {0 if center else 10}px;border-radius:11px;"
                    f"font-size:15px;color:{T['ink']};}}"
                    f"QPushButton:hover{{background:{T['paper2']};}}")
                b.clicked.connect(lambda _=False, f=fn: self._run(f))
                pl.addWidget(b)

        cancel = QPushButton("取消")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setFixedHeight(44)
        cancel.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;color:{T['ink3']};"
            f"font-size:14px;}}")
        cancel.clicked.connect(self.close)
        pl.addWidget(cancel)

        v.addWidget(self.panel)
        self.setGeometry(self._host.rect())
        self._host.installEventFilter(self)

    # ---------- 交互 ----------
    def _run(self, fn):
        self.close()
        if fn is not None:
            QTimer.singleShot(0, fn)

    def _submit_text(self):
        if self._edit is None:
            return
        text = self._edit.text().strip()
        if not text:
            return
        fn = self._on_text
        self.close()
        if fn is not None:
            QTimer.singleShot(0, lambda: fn(text))

    def show_sheet(self):
        self.setGeometry(self._host.rect())
        self.show()
        self.raise_()
        self.setFocus(Qt.OtherFocusReason)
        if self._edit is not None:
            QTimer.singleShot(30, self._edit.setFocus)

    def eventFilter(self, obj, ev):
        if obj is self._host and ev.type() == QEvent.Resize:
            self.setGeometry(self._host.rect())
        return super().eventFilter(obj, ev)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(e)

    def mousePressEvent(self, e):
        # 点面板外的遮罩就关（面板自己会吃掉点击）
        if not self.panel.geometry().contains(e.position().toPoint()):
            self.close()
            return
        super().mousePressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 78))
        p.drawRect(self.rect())

    def closeEvent(self, e):
        try:
            self._host.removeEventFilter(self)
        except Exception:
            pass
        super().closeEvent(e)


class NavDock(QFrame):
    """底部 dock 的深色圆角胶囊（图标区）。"""

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T["deep"]))
        p.drawRect(self.rect())


class NavButton(QPushButton):
    """底部导航：只画图标（无文字），在圆角胶囊里垂直居中；选中态用主题色浅底。"""

    def __init__(self, key: str, label: str, parent=None):
        super().__init__("", parent)
        self.key = key
        self.label = label
        self.setObjectName("tab")
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFixedHeight(58)

    def sizeHint(self):
        return QSize(80, 58)

    def minimumSizeHint(self):
        # 只画一个图标，窄屏（360dp）下允许压缩到 36px，
        # 否则 4 个 80px 的按钮会把整窗顶宽，右侧被裁掉。
        return QSize(36, 58)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        active = self.isChecked()
        # 未选中图标使用页面中间的浅背景色；选中态仍是主题色 + 浅色胶囊。
        tid = getattr(self.window(), "theme_id", None)
        col = QColor(T["brand"]) if active else theme.page_bg_color(tid)
        w, h = self.width(), self.height()

        if active:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T["brand_soft"]))
            # 紧凑胶囊，只包住图标，不占满整个 tab 槽位
            pw = min(66.0, w - 10.0)
            p.drawRoundedRect(QRectF((w - pw) / 2, (h - 46) / 2, pw, 46), 15, 15)

        pen = QPen(col, 1.8)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        cx = w / 2
        r = QRectF(cx - 12, (h - 24) / 2, 24, 24)
        self._icon(p, self.key, r)

    @staticmethod
    def _icon(p: QPainter, key: str, r: QRectF):
        c = r.center()
        if key == "today":
            # 太阳：今日
            p.drawEllipse(c, 4.0, 4.0)
            for i in range(8):
                a = math.radians(i * 45)
                p.drawLine(
                    QPointF(c.x() + math.cos(a) * 6.3, c.y() + math.sin(a) * 6.3),
                    QPointF(c.x() + math.cos(a) * 8.4, c.y() + math.sin(a) * 8.4))
        elif key == "library":
            # 单张卡片 + 顶部一条横线（按 24px 画布等比居中）
            w, h = r.width(), r.height()
            p.drawRoundedRect(
                QRectF(r.left() + w * 0.23, r.top() + h * 0.17, w * 0.54, h * 0.66),
                3.0, 3.0)
            p.drawLine(QPointF(r.left() + w * 0.36, r.top() + h * 0.36),
                       QPointF(r.left() + w * 0.64, r.top() + h * 0.36))
        elif key == "plan":
            # 征途：折页地图（外轮廓一圈 + 两道折痕）
            def _p(fx, fy):
                return QPointF(r.left() + fx * r.width(), r.top() + fy * r.height())
            outline = [_p(0.10, 0.26), _p(0.36, 0.14), _p(0.64, 0.26), _p(0.90, 0.14),
                       _p(0.90, 0.74), _p(0.64, 0.86), _p(0.36, 0.74), _p(0.10, 0.86)]
            for i, pt in enumerate(outline):
                p.drawLine(pt, outline[(i + 1) % len(outline)])
            p.drawLine(_p(0.36, 0.14), _p(0.36, 0.74))
            p.drawLine(_p(0.64, 0.26), _p(0.64, 0.86))
        elif key == "insights":
            # 统计：圆饼（外圈线 + 右上角一块实心扇区）
            col = p.pen().color()
            w, h = r.width(), r.height()
            box = QRectF(r.left() + w * 0.08, r.top() + h * 0.08, w * 0.84, h * 0.84)
            p.setPen(QPen(col, 1.7))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(box)
            path = QPainterPath(box.center())
            path.arcTo(box, 90, -90)
            path.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawPath(path)

class Bar(QProgressBar):
    """细进度条（QProgressBar 样式化，自动跟随宽度）。"""

    def __init__(self, pct: float, color: str | None = None, height=7, parent=None):
        super().__init__(parent)
        self.setMaximum(100)
        self.setValue(int(max(0, min(100, pct))))
        self.setTextVisible(False)
        self.setFixedHeight(height)
        c = color or T["brand"]
        self.setStyleSheet(
            "QProgressBar{background:%s;border:none;border-radius:%dpx;}"
            "QProgressBar::chunk{background:%s;border-radius:%dpx;}"
            % (T["paper2"], height // 2, c, height // 2)
        )


class Ring(QWidget):
    def __init__(self, pct: float, size=76, width=7, track=None, fill=None, parent=None):
        super().__init__(parent)
        self.pct = max(0, min(100, pct))
        self.lw = width
        self.track = track or T["paper2"]
        self.fill = fill or T["brand"]
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.lw / 2, self.lw / 2, self.width() - self.lw, self.height() - self.lw)
        p.setPen(QPen(QColor(self.track), self.lw))
        p.drawArc(rect, 0, 360 * 16)
        p.setPen(QPen(QColor(self.fill), self.lw, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(rect, 90 * 16, -int(360 * 16 * self.pct / 100))
        p.setPen(QColor(T["ink"]))
        f = QFont(theme.FONT, max(9, int(self.width() / 5)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, f"{int(self.pct)}%")


class Bars(QWidget):
    def __init__(self, values: list[int], parent=None):
        super().__init__(parent)
        self.values = values or [0]
        self.setFixedHeight(96)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = len(self.values)
        mx = max(self.values) or 1
        gap = 5
        bw = (self.width() - gap * (n - 1)) / n
        base = self.height() - 14
        for i, v in enumerate(self.values):
            h = max(6, (v / mx) * (base - 4))
            x = i * (bw + gap)
            r = QRectF(x, base - h, bw, h)
            if i == 0:
                g = QLinearGradient(r.topLeft(), r.bottomLeft())
                g.setColorAt(0, QColor(T["brand"]))
                g.setColorAt(1, QColor(T["brand2"]))
                p.setBrush(QBrush(g))
                p.setPen(Qt.NoPen)
            else:
                p.setBrush(QColor(T["paper2"]))
                p.setPen(Qt.NoPen)
            p.drawRoundedRect(r, 3, 3)
            if i == 0:
                p.setPen(QColor(T["ink2"]))
                p.setFont(QFont(theme.FONT, theme.MIN_FONT_PT))
                p.drawText(QRectF(x - 6, base + 2, bw + 12, 16), Qt.AlignCenter, "今天")


class MonthHeat(QWidget):
    """当月活跃日历：7 列（周一→周日），格子里写日期号，颜色深浅=当天复习次数。"""

    WEEK = "一二三四五六日"

    def __init__(self, cells: list, today: int | None = None, parent=None):
        super().__init__(parent)
        # cells: None 或 (日号, 当天次数)，长度补齐到 7 的倍数
        self.cells = list(cells)
        self.today = today
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(160)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = len(self.cells)
        if not n:
            return
        cols = 7
        rows = max(1, (n + cols - 1) // cols)
        gap = 4.0
        inset = 2.0
        header_h = float(theme.MIN_FONT_PX + 7)
        w, h = float(self.width()), float(self.height())
        cell_w = (w - 2 * inset - gap * (cols - 1)) / cols
        cell_h = (h - 2 * inset - header_h - gap * (rows - 1)) / rows
        cell = max(14.0, min(cell_w, cell_h))
        grid_w = cols * cell + gap * (cols - 1)
        grid_h = rows * cell + gap * (rows - 1)
        x0 = (w - grid_w) / 2
        y0 = inset + header_h + max(0.0, (h - 2 * inset - header_h - grid_h) / 2)

        # 星期表头
        f = QFont(theme.FONT)
        f.setPixelSize(theme.MIN_FONT_PX)
        p.setFont(f)
        p.setPen(QColor(T["ink2"]))
        for c, ch in enumerate(self.WEEK):
            p.drawText(QRectF(x0 + c * (cell + gap), inset, cell, header_h),
                       Qt.AlignCenter, ch)

        counts = [item[1] for item in self.cells if item]
        mx = max(counts) if counts else 1
        for i, item in enumerate(self.cells):
            if not item:
                continue
            day, count = item
            r, c = divmod(i, cols)
            x = x0 + c * (cell + gap)
            y = y0 + r * (cell + gap)
            a = (0.10 + 0.80 * (count / mx)) if count else 0.07
            bg = QColor(T["brand"])
            bg.setAlphaF(a)
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF(x, y, cell, cell), 4, 4)

            is_today = day == self.today
            if is_today:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor("#FFFFFF" if a > 0.5 else T["brand"]), 1.8))
                p.drawRoundedRect(QRectF(x + 0.9, y + 0.9, cell - 1.8, cell - 1.8),
                                  3.2, 3.2)

            f2 = QFont(theme.FONT)
            f2.setPixelSize(theme.MIN_FONT_PX)
            f2.setBold(count > 0 or is_today)
            p.setFont(f2)
            if a > 0.5:
                fg = QColor("#FFFFFF")
            elif is_today:
                fg = QColor(T["brand"])
            else:
                fg = QColor(T["ink2"])
            p.setPen(fg)
            p.drawText(QRectF(x, y, cell, cell), Qt.AlignCenter, str(day))


class Radar(QWidget):
    def __init__(self, metrics: list[tuple[str, int]], size=220, parent=None):
        super().__init__(parent)
        self.metrics = metrics
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        R = min(cx, cy) * 0.66
        n = len(self.metrics)
        if not n:
            return

        def pt(i, ratio):
            a = math.radians(-90 + i * 360 / n)
            return QPointF(cx + math.cos(a) * R * ratio, cy + math.sin(a) * R * ratio)

        p.setPen(QPen(QColor(T["line"]), 1))
        for ratio in (0.33, 0.66, 1.0):
            path = QPainterPath(pt(0, ratio))
            for i in range(1, n):
                path.lineTo(pt(i, ratio))
            path.closeSubpath()
            p.drawPath(path)
        for i in range(n):
            p.drawLine(QPointF(cx, cy), pt(i, 1.0))

        poly = QPainterPath(pt(0, max(0.05, self.metrics[0][1] / 100)))
        for i in range(1, n):
            poly.lineTo(pt(i, max(0.05, self.metrics[i][1] / 100)))
        poly.closeSubpath()
        fill = QColor(T["brand"])
        fill.setAlpha(48)
        p.setBrush(fill)
        p.setPen(QPen(QColor(T["brand"]), 1.8))
        p.drawPath(poly)

        p.setPen(QColor(T["ink2"]))
        f = QFont(theme.FONT, theme.MIN_FONT_PT)
        p.setFont(f)
        for i, (name, val) in enumerate(self.metrics):
            q = pt(i, 1.22)
            p.drawText(QRectF(q.x() - 20, q.y() - 8, 40, 16), Qt.AlignCenter, name)


# ---------------------------------------------------------------- 复习

class OptionRow(ClickFrame):
    clicked_index = Signal(int)

    def __init__(self, index: int, text: str, multi=False, parent=None):
        super().__init__(parent)
        self.index = index
        self.multi = multi
        self.state = "idle"
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)
        self.key = QLabel("ABCD"[index] if not multi else "")
        self.key.setFixedSize(20, 20)
        self.key.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.key)
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setStyleSheet("font-size:14px;")
        self.label.setMinimumHeight(wrap_height(text, 13, 286))
        lay.addWidget(self.label, 1)
        self._apply()
        self.clicked.connect(lambda: self.clicked_index.emit(self.index))

    def set_state(self, state: str):
        self.state = state
        self._apply()

    def _apply(self):
        bg, border, fg = T["panel"], T["line"], T["ink"]
        if self.state == "picked":
            border, bg = T["ink"], T["panel"]
        elif self.state == "correct":
            border, bg, fg = T["green"], T["green_soft"], T["green"]
        elif self.state == "wrong":
            border, bg, fg = T["red"], T["red_soft"], T["red"]
        elif self.state == "dim":
            bg, fg = T["paper2"], T["ink3"]
        self.setObjectName("optRow")
        self.setStyleSheet(
            f"QFrame#optRow{{background:{bg};border:1px solid {border};border-radius:13px;}}"
        )
        key_bg = T["paper2"] if self.state in ("idle", "dim") else (
            T["green"] if self.state == "correct" else T["red"] if self.state == "wrong" else T["ink"])
        key_fg = T["ink2"] if self.state in ("idle", "dim") else T["panel"]
        if self.multi:
            self.key.setText("✓" if self.state in ("picked", "correct") else ("✕" if self.state == "wrong" else ""))
        self.key.setStyleSheet(
            f"background:{key_bg};color:{key_fg};border-radius:6px;font-size:12px;font-weight:700;"
        )
        self.label.setStyleSheet(f"font-size:14px;color:{fg};")


class RatingButton(ClickFrame):
    clicked_rating = Signal(int)

    def __init__(self, idx: int, label: str, hint: str,
                 fg: str | None = None, parent=None):
        super().__init__(parent)
        self.idx = idx
        self.setObjectName("rateBtn")
        fg = fg or T["ink"]
        # 纯白卡片、不加边框和装饰，四档只靠文字颜色区分；
        # 一层轻阴影让白卡浮在纸面上，不至于糊成一片。
        self.setStyleSheet(
            "QFrame#rateBtn{background:#FFFFFF;border:none;border-radius:16px;}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(9, 11, 9, 10)
        lay.setSpacing(5)
        t = QLabel(label)
        t.setAlignment(Qt.AlignCenter)
        t.setStyleSheet(f"font-size:15.5px;font-weight:800;letter-spacing:0.5px;color:{fg};")
        h = QLabel(hint)
        h.setAlignment(Qt.AlignCenter)
        # 间隔预览：同色小字，和白卡一起保持干净
        h.setStyleSheet(
            "background:transparent;border:none;"
            "padding:0px;font-size:12px;font-weight:600;"
            f"color:{fg};")
        hw = QHBoxLayout()
        hw.setContentsMargins(0, 0, 0, 0)
        hw.setSpacing(0)
        hw.addStretch(1)
        hw.addWidget(h)
        hw.addStretch(1)
        lay.addWidget(t)
        lay.addLayout(hw)
        self._hint = h
        shadow(self, radius=14, alpha=26, dy=3)
        self.clicked.connect(lambda: self.clicked_rating.emit(self.idx))

    def set_hint(self, text: str):
        """只换下面那行间隔预览（换卡时复用按钮，不再重建）。"""
        self._hint.setText(text)


class RateSegment(ClickFrame):
    """AnkiDroid 风格评分块：实色底、白字，时间在上、档位在下，方角通栏。"""

    rated = Signal(int)

    def __init__(self, idx: int, name: str, color: str, parent=None):
        super().__init__(parent)
        self.idx = idx
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)
        self._name = name
        self._color = QColor(color)
        self._active = False
        self._hover = False

        v = QVBoxLayout(self)
        v.setContentsMargins(4, 7, 4, 9)
        v.setSpacing(0)
        v.addStretch(1)
        self._h = QLabel("")          # 时间（在上，小号）
        self._h.setAlignment(Qt.AlignCenter)
        v.addWidget(self._h)
        self._t = QLabel(name)        # 档位（在下，大字）
        self._t.setAlignment(Qt.AlignCenter)
        v.addWidget(self._t)
        v.addStretch(1)
        self._restyle()
        self.clicked.connect(lambda: self.rated.emit(self.idx))

    # ---- 状态 ----
    def set_hint(self, text: str):
        self._h.setText(text)

    def set_active(self, on: bool):
        self._active = on
        self.update()

    def _restyle(self):
        self._h.setStyleSheet(
            "background:transparent;font-size:12px;font-weight:600;"
            "color:rgba(255,255,255,225);")
        self._t.setStyleSheet(
            "background:transparent;font-size:16px;font-weight:700;color:#FFFFFF;")

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        fill = QColor(self._color)
        if self._active:
            fill = fill.darker(115)
        elif self._hover:
            fill = fill.darker(108)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(fill)
        # 每块内缩 2px + 14px 圆角 → 块之间出现透明间隙
        p.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 14, 14)


class RateBar(QFrame):
    """底部评分条：四块圆角实色，块间有透明间隙。"""

    rated = Signal(int)

    HEIGHT = 64

    def __init__(self, rates, parent=None):
        super().__init__(parent)
        self.setObjectName("rateBar")
        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        row = QHBoxLayout(self)
        row.setContentsMargins(4, 0, 4, 0)    # 左右各留 4px 视觉内缩
        row.setSpacing(2)                     # 块间间隙与左右外边距一致（各段再内缩 2px）
        self.buttons = []
        for idx, name, color, _pale, _edge, _fg in rates:
            seg = RateSegment(idx, name, color)
            seg.rated.connect(self.rated)
            row.addWidget(seg, 1)
            self.buttons.append(seg)

    # ---- 显示/隐藏四档 ----
    def set_segments_visible(self, on: bool):
        self.setVisible(on)

    def segments_visible(self) -> bool:
        return self.isVisible()

    def full_height(self) -> int:
        return self.HEIGHT


class SelectBox(QWidget):
    """卡组前的勾选框（单选，只靠外部保证唯一）。"""

    toggled = Signal(bool)

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self._checked = checked
        self.setFixedSize(20, 20)
        self.setCursor(Qt.PointingHandCursor)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, v: bool):
        self._checked = bool(v)
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.setChecked(not self._checked)
            self.toggled.emit(self._checked)
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, 18, 18)
        if self._checked:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T["brand"]))
            p.drawRoundedRect(r, 5, 5)
            p.setPen(QPen(QColor("#FFFFFF"), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            path = QPainterPath()
            c = r.center()
            path.moveTo(c.x() - 3.6, c.y() + 0.2)
            path.lineTo(c.x() - 1.0, c.y() + 3.0)
            path.lineTo(c.x() + 3.8, c.y() - 3.0)
            p.drawPath(path)
        else:
            p.setPen(QPen(QColor("#C9C4B8"), 1.6))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(r, 5, 5)


class SwipeRow(QWidget):
    """一行内容 + 左滑从右侧滑入的操作按钮（内容不位移，标题始终可见）。

    - 轻点 → clicked
    - 左滑 → 按钮滑入
    - 右滑 / 点一下 → 收回
    """

    clicked = Signal()
    action = Signal(str)
    drag_started = Signal()
    drag_moved = Signal(float)      # 全局 y
    drag_finished = Signal()

    def __init__(self, body: QWidget, actions, height=66, parent=None):
        super().__init__(parent)
        self._offset = 0.0        # 已露出的宽度
        self._dragging = False
        self._press = None
        self._start = 0.0
        self._moved = False

        self.body = body
        self.body.setParent(self)
        # 整行由 SwipeRow 自己处理鼠标（子控件穿透），否则按下事件会被子控件吞掉
        self.body.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.body.show()

        self.panel = QWidget(self)
        pl = QHBoxLayout(self.panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(6)
        pl.addStretch(1)
        self.buttons = {}
        for key, text, color in actions:
            b = QPushButton(text)
            b.setFixedSize(58, 46)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton{{background:{color};color:#FFFFFF;border:none;"
                f"border-radius:12px;font-size:13px;font-weight:600;}}"
            )
            b.clicked.connect(lambda _, k=key: self.action.emit(k))
            pl.addWidget(b, 0, Qt.AlignVCenter)
            self.buttons[key] = b
        self.panel_w = 58 * len(actions) + 6 * (len(actions) - 1)
        self.setFixedHeight(height)

        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

        # 长按 320ms 进入拖动排序
        self._lp = QTimer(self)
        self._lp.setSingleShot(True)
        self._lp.setInterval(320)
        self._lp.timeout.connect(self._enter_drag)

    # ---- 位移属性：0 = 收起，panel_w = 完全露出 ----
    def get_offset(self) -> float:
        return self._offset

    def set_offset(self, v: float):
        self._offset = max(0.0, min(float(self.panel_w), float(v)))
        self._layout_children()

    offset = Property(float, get_offset, set_offset)

    def _layout_children(self):
        w, h = self.width(), self.height()
        self.body.setGeometry(0, 0, w, h)
        self.body.lower()
        self.panel.setGeometry(int(w - self._offset), 0, self.panel_w, h)
        self.panel.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._layout_children()

    # ---- 开合 ----
    def open(self):
        self._animate_to(self.panel_w)

    def close(self):
        self._animate_to(0.0)

    def is_open(self) -> bool:
        return self._offset > 4

    def _animate_to(self, target: float):
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(float(target))
        self._anim.start()

    # ---- 手势 ----
    def _enter_drag(self):
        if self._press is None:
            return
        self._dragging = True
        self.setCursor(Qt.ClosedHandCursor)
        self.drag_started.emit()

    # ---- 鼠标 ----
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press = e.position().x()
            self._press_y = e.position().y()
            self._start = self._offset
            self._moved = False
            self._dragging = False
            self._lp.start()
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._press is None:
            return super().mouseMoveEvent(e)
        dx = e.position().x() - self._press
        dy = e.position().y() - self._press_y
        if self._dragging:
            self.drag_moved.emit(e.globalPosition().y())
            e.accept()
            return
        if abs(dx) > 6 or abs(dy) > 6:
            self._moved = True
            self._lp.stop()
        if self._moved:
            self.set_offset(self._start - dx)
        e.accept()

    def mouseReleaseEvent(self, e):
        self._lp.stop()
        if self._press is None:
            return super().mouseReleaseEvent(e)
        if self._dragging:
            self._dragging = False
            self.setCursor(Qt.PointingHandCursor)
            self.drag_finished.emit()
        elif not self._moved:
            if self.is_open():
                self.close()
            else:
                self.clicked.emit()
        else:
            self._animate_to(self.panel_w if self._offset > self.panel_w * 0.5 else 0.0)
        self._press = None
        e.accept()

    def eventFilter(self, obj, ev):
        if obj is not self.body:
            return False
        t = ev.type()
        if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
            self._press = ev.position().x()
            self._press_y = ev.position().y()
            self._start = self._offset
            self._moved = False
            self._dragging = False
            self._lp.start()
            return False
        if t == QEvent.MouseMove and self._press is not None:
            dx = ev.position().x() - self._press
            dy = ev.position().y() - self._press_y
            if self._dragging:
                self.drag_moved.emit(ev.globalPosition().y())
                return True
            if abs(dx) > 6 or abs(dy) > 6:
                self._moved = True
                self._lp.stop()
            if self._moved:
                self.set_offset(self._start - dx)
            return True
        if t == QEvent.MouseButtonRelease and self._press is not None:
            self._lp.stop()
            if self._dragging:
                self._dragging = False
                self.setCursor(Qt.PointingHandCursor)
                self.drag_finished.emit()
                self._press = None
                return True
            if not self._moved:
                if self.is_open():
                    self.close()
                else:
                    self.clicked.emit()
            else:
                self._animate_to(self.panel_w if self._offset > self.panel_w * 0.5 else 0.0)
            self._press = None
            return True
        return False


class TemplateTile(ClickFrame):
    """模板缩略图：按模板真实配色画一张迷你卡（页面底 / 卡片底 / 书签）。"""

    clicked_tpl = Signal(str)

    def __init__(self, key: str, pal: dict, selected=False, parent=None):
        super().__init__(parent)
        self.key = key
        self.pal = pal
        self.selected = selected
        self.setFixedHeight(104)
        self.setMinimumWidth(96)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda: self.clicked_tpl.emit(self.key))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        r = QRectF(0, 0, w, h)
        pal = self.pal

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal["page"]))
        p.drawRoundedRect(r, 12, 12)

        card = QRectF(7, 7, w - 14, h - 34)
        p.setBrush(QColor(pal["front"]))
        p.drawRoundedRect(card, 8, 8)

        rb = QRectF(card.x() + 7, card.y() + 7, 30, 13)
        p.setBrush(QColor(pal["label"]))
        p.drawRoundedRect(rb, 3, 3)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(rb.x() + 4.5, rb.center().y()), 1.5, 1.5)

        # 缩略图里只画示意线条，不写 6~7pt 的小字：那些字号在手机上本来就看不清，
        # 真正的内容在上方的大预览里已经完整展示。
        body = QColor(pal["fg"])
        body.setAlpha(150)
        p.setBrush(body)
        p.setPen(Qt.NoPen)
        for i, frac in enumerate((0.72, 0.9, 0.6)):
            p.drawRoundedRect(
                QRectF(card.x() + 8, card.y() + 26 + i * 7,
                       (card.width() - 16) * frac, 3), 1.5, 1.5)

        p.setPen(QColor(T["brand"] if self.selected else T["ink"]))
        f3 = QFont(theme.FONT, 9)
        f3.setBold(True)
        p.setFont(f3)
        p.drawText(QRectF(8, h - 26, w - 14, 20), Qt.AlignLeft | Qt.AlignVCenter,
                   ("✓ " if self.selected else "") + pal["name"])

        if self.selected:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(T["brand"]), 2))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 12, 12)


def _on_android() -> bool:
    import os as _os
    import sys as _sys
    return (_sys.platform == "android"
            or bool(_os.environ.get("ANDROID_PRIVATE")
                    or _os.environ.get("ANDROID_ARGUMENT")))


def shadow(w: QWidget, radius=24, alpha=38, dy=8):
    # 安卓上 QGraphicsDropShadowEffect 走软件渲染，滚动时会明显掉帧：直接不装。
    if _on_android():
        return
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(radius)
    eff.setOffset(0, dy)
    c = QColor(T["ink"])
    c.setAlpha(alpha)
    eff.setColor(c)
    w.setGraphicsEffect(eff)


def center_on_screen(win):
    """把窗口放到屏幕正中间。"""
    try:
        screen = win.screen() or QGuiApplication.primaryScreen()
        if not screen:
            return
        g = screen.availableGeometry()
        fg = win.frameGeometry()
        fg.moveCenter(g.center())
        win.move(fg.topLeft())
    except Exception:
        pass


def center_dialog(dlg, parent):
    """把弹窗放到父窗口正中间（show 之后再校正一次，拿到真实边框）。"""
    def _do():
        try:
            p = parent.window() if parent is not None else None
            if p is not None:
                fg = dlg.frameGeometry()
                fg.moveCenter(p.frameGeometry().center())
                dlg.move(fg.topLeft())
        except Exception:
            pass

    _do()
    QTimer.singleShot(0, _do)


def clear_layout(lay):
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())
