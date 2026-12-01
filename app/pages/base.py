# -*- coding: utf-8 -*-
"""pages/base.py - 页面基类与通用排版件。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QScrollArea, QSizePolicy, QLayout, QFrame)

import theme
import widgets as W


class Page(QWidget):
    """可滚动页面基类：内容放在 self.body 里。"""

    # 是否显示右侧细滚动条；四个主 Tab 页会关掉，只保留内容滚动能力。
    SHOW_SCROLLBAR = True

    # 所有页面统一使用同一组文具
    STATIONERY = {"*": ("pencil", "book", "ruler", "eraser")}

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.stationery = self.STATIONERY["*"]
        self.store = app.store
        # 页面自身不能把窗口顶宽：窄屏（360dp 等）下否则会整页右移、右侧被裁。
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        outer = QVBoxLayout(self)
        self.outer = outer
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.setSizeConstraint(QLayout.SetNoConstraint)

        # 顶部色带固定在滚动区之外：返回 / 标题 / ＋ 不会被滚走
        self.band_host = QWidget()
        self.band_lay = QVBoxLayout(self.band_host)
        self.band_lay.setContentsMargins(0, 0, 0, 0)
        self.band_lay.setSpacing(0)
        self.band_lay.setSizeConstraint(QLayout.SetNoConstraint)
        self.band_host.hide()
        outer.addWidget(self.band_host)

        self.scroll = QScrollArea()
        self.thin = None
        if self.SHOW_SCROLLBAR:
            # 细滚动条作为浮层挂在页面上，不占 QScrollArea 的布局宽度
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.thin = W.ThinBar(self)
            self.thin.hide()
            self.thin.raise_()
            self.scroll.verticalScrollBar().valueChanged.connect(self.thin.set_smooth)
            self.scroll.verticalScrollBar().rangeChanged.connect(
                lambda _lo, _hi: self.thin.setRange(0, max(0, _hi)))
            self.thin.valueChanged.connect(self.scroll.verticalScrollBar().setValue)
            self.scroll.verticalScrollBar().rangeChanged.connect(
                lambda _lo, _hi: self._sync_thin())
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumWidth(0)
        # 无边框：视口原点固定为 (0,0)，配合 _ViewportPin 才能正确复位。
        self.scroll.setFrameShape(QFrame.NoFrame)
        # 手机上下滑动总是回弹：用 QScroller 接管并关闭 overshoot
        try:
            from PySide6.QtWidgets import QScroller, QScrollerProperties
            QScroller.grabGesture(self.scroll.viewport(),
                                  QScroller.LeftMouseButtonGesture)
            sc = QScroller.scroller(self.scroll.viewport())
            props = sc.scrollerProperties()
            props.setScrollMetric(QScrollerProperties.OvershootPolicy,
                                  QScrollerProperties.OvershootAlwaysOff)
            props.setScrollMetric(QScrollerProperties.VerticalOvershootPolicy,
                                  QScrollerProperties.OvershootAlwaysOff)
            sc.setScrollerProperties(props)
        except Exception:
            pass
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # 竖向滚动条策略。
        # 主 Tab 页（SHOW_SCROLLBAR=False）：始终占 2px 宽、但完全透明。
        #   “始终占位”是关键：若用 AsNeeded，滚动条出现/消失会让视口宽度在
        #   滚动途中变 2px → 文字重新换行 → 内容高度变化 → 滚动位置被挤动，
        #   连续滑动时看起来就像页面在回弹。固定占位后视口宽度恒定，不再重排。
        # 子页面：4px 自绘条，始终占位；不能滚时 ThinBar 自己什么都不画。
        if self.SHOW_SCROLLBAR:
            # 子页面用自绘浮层细条，原生滚动条必须彻底关掉，不占布局宽度
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        else:
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        if not self.SHOW_SCROLLBAR:
            bar = self.scroll.verticalScrollBar()
            bar.setFixedWidth(2)
            bar.setStyleSheet(
                "QScrollBar:vertical{background:transparent;width:2px;margin:0px;border:none;}"
                "QScrollBar::handle:vertical{background:transparent;min-height:0px;border:none;}"
                "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0px;}"
                "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}"
            )
        # 页面自己铺底（顶部淡主题色 → 下方纸色），并标记为不透明：
        # 滚动时 Qt 只需要重绘露出来的那一条，不会把整窗底色重新合成一遍。
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.content = QWidget()
        self.content.setMinimumWidth(0)
        # 宽度策略 Ignored：让 QScrollArea 可以把内容压到视口宽度，
        # 不再被内部控件的最小宽度顶住（这是右侧被裁的直接原因）。
        self.content.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.content_lay = QVBoxLayout(self.content)
        self.content_lay.setContentsMargins(0, 0, 0, 0)
        self.content_lay.setSpacing(0)
        # 禁止布局把内容控件的最小宽度写成自己的最小尺寸，否则窗口缩小后
        # 页面会卡在旧宽度上（例如 364），右侧永远差几个像素。
        self.content_lay.setSizeConstraint(QLayout.SetNoConstraint)

        # 页面正文（浅纸底 + 20px 边距）
        self.body_host = QWidget()
        self.body_host.setMinimumWidth(0)
        self.body = QVBoxLayout(self.body_host)
        self.body.setContentsMargins(20, 14, 20, 16)
        self.body.setSpacing(12)
        self.body.setAlignment(Qt.AlignTop)
        self.body.setSizeConstraint(QLayout.SetNoConstraint)
        self.content_lay.addWidget(self.body_host, 1)
        self.scroll.setWidget(self.content)
        # 视口尺寸变化时把内容的最大宽度跟着视口收缩/放大；只改最大宽度，
        # 不用固定宽度，避免窗口缩小时被上一次的宽度顶住。
        self.scroll.viewport().installEventFilter(self)
        self._sync_content_width()
        outer.addWidget(self.scroll, 1)

    def _sync_content_width(self):
        width = self.scroll.viewport().width()
        if width <= 0:
            return
        if self.content.maximumWidth() != width:
            self.content.setMaximumWidth(width)
        if self.content.minimumWidth() != 0:
            self.content.setMinimumWidth(0)
        self.scroll.horizontalScrollBar().setValue(0)

    def eventFilter(self, watched, event):
        if (watched is self.scroll.viewport()
                and event.type() == QEvent.Type.Resize):
            self._sync_content_width()
        return super().eventFilter(watched, event)

    def _sync_thin(self):
        """浮层细滚动条：贴右侧留白、不占布局，能否滚动决定显示。"""
        if getattr(self, "thin", None) is None:
            return
        r = self.scroll.geometry()
        self.thin.setGeometry(self.width() - 6, r.y() + 4, 4, max(0, r.height() - 8))
        sb = self.scroll.verticalScrollBar()
        self.thin.setVisible(sb.maximum() > 0)
        if sb.maximum() > 0:
            self.thin.prime(sb.value())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._sync_thin()

    def on_show(self):
        self.build()
        self._sync_thin()
        self._sync_content_width()

    def build(self):
        W.clear_layout(self.body)
        self._clear_band()
        self.band_host.hide()
        self.body_host.show()

    def paintEvent(self, e):
        p = QPainter(self)
        theme.paint_page_bg(p, self.rect(), getattr(self.app, "theme_id", None))

    def _clear_band(self):
        if hasattr(self, "band_lay"):
            W.clear_layout(self.band_lay)

    def set_band(self, band: QWidget):
        self._clear_band()
        self.band_lay.addWidget(band)
        self.band_host.show()

    # ---------- 通用排版 ----------
    def appbar(self, title: str, eyebrow: str | None = None,
               back=None, right: QWidget | None = None):
        band = W.BandHeader(self.stationery)
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        if back:
            btn = W.BackButton(30)
            btn.set_light(False)
            btn.clicked.connect(back)
            lay.addWidget(btn, 0, Qt.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(2)
        h = QLabel(title)
        h.setObjectName("h1")
        col.addWidget(h)
        lay.addLayout(col, 1)
        if right is not None:
            lay.addWidget(right, 0, Qt.AlignVCenter)
        band.lay.addWidget(row)
        self.set_band(band)
        return row

    def hero(self, title: str, sub: str | None = None,
             right: QWidget | None = None):
        """大标题 + 下方副标题（放在深色色带里）。"""
        band = W.BandHeader(self.stationery)
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        col = QVBoxLayout()
        col.setSpacing(1)
        h = QLabel(title)
        h.setObjectName("h1")
        col.addWidget(h)
        lay.addLayout(col, 1)
        if right is not None:
            lay.addWidget(right, 0, Qt.AlignVCenter)
        band.lay.addWidget(row)
        self.set_band(band)
        return row

    def section(self, title: str, action: QWidget | None = None):
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(2, 10, 2, 0)
        lay.setSpacing(8)
        lay.addWidget(W.AccentBar(12, 3), 0, Qt.AlignVCenter)
        t = QLabel(title)
        t.setObjectName("h2")
        lay.addWidget(t, 1)
        if action is not None:
            lay.addWidget(action)
        self.body.addWidget(row)
        return row

    def add(self, w: QWidget):
        self.body.addWidget(w)
        return w

    def stretch(self):
        self.body.addStretch(1)

    def line(self):
        self.body.addWidget(W.HLine())


def hrow(*widgets_, spacing=8, margins=(0, 0, 0, 0)):
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    for x in widgets_:
        if isinstance(x, int):
            lay.addStretch(x)
        else:
            lay.addWidget(x)
    return w


def vrow(*widgets_, spacing=6, margins=(0, 0, 0, 0)):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    for x in widgets_:
        if isinstance(x, int):
            lay.addStretch(x)
        else:
            lay.addWidget(x)
    return w


def label(text: str, kind: str | None = None, wrap=False, size=None):
    lb = QLabel(text)
    if kind:
        lb.setObjectName(kind)
    if wrap:
        lb.setWordWrap(True)
    if size:
        lb.setStyleSheet(f"font-size:{size}px;")
    return lb


def metric(value: str, caption: str) -> QWidget:
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(1)
    v = QLabel(value)
    v.setStyleSheet("font-size:21px;font-weight:600;")
    c = QLabel(caption)
    c.setObjectName("sub")
    lay.addWidget(v)
    lay.addWidget(c)
    return box
