# -*- coding: utf-8 -*-
"""pages/base.py - 页面基类与通用排版件。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QScrollArea)

import theme
import widgets as W


class Page(QWidget):
    """可滚动页面基类：内容放在 self.body 里。"""

    # 所有页面统一使用同一组文具
    STATIONERY = {"*": ("pencil", "book", "ruler", "eraser")}

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.stationery = self.STATIONERY["*"]
        self.store = app.store
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # 顶部色带固定在滚动区之外：返回 / 标题 / ＋ 不会被滚走
        self.band_host = QWidget()
        self.band_lay = QVBoxLayout(self.band_host)
        self.band_lay.setContentsMargins(0, 0, 0, 0)
        self.band_lay.setSpacing(0)
        self.band_host.hide()
        outer.addWidget(self.band_host)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # 竖向滚动条固定在右侧会占掉约 4px 宽度：内容区变窄且右侧边距少一截，
        # 所有页面看起来都是「左宽右窄」。这里直接常关滚动条（手指拖动靠 QScroller，
        # 桌面滚轮仍由 QScrollArea 处理），视口与页面等宽，左右边距才能真正对称。
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # 页面自己铺底（顶部淡主题色 → 下方纸色），并标记为不透明：
        # 滚动时 Qt 只需要重绘露出来的那一条，不会把整窗底色重新合成一遍。
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.content = QWidget()
        self.content_lay = QVBoxLayout(self.content)
        self.content_lay.setContentsMargins(0, 0, 0, 0)
        self.content_lay.setSpacing(0)

        # 页面正文（浅纸底 + 20px 边距）
        self.body_host = QWidget()
        self.body = QVBoxLayout(self.body_host)
        self.body.setContentsMargins(20, 14, 20, 16)
        self.body.setSpacing(12)
        self.body.setAlignment(Qt.AlignTop)
        self.content_lay.addWidget(self.body_host, 1)
        self.scroll.setWidget(self.content)
        # 不能只依赖 widgetResizable：子控件 minimumSizeHint 稍大于视口时，
        # QScrollArea 会把 content 撑宽，右侧随即被裁掉（窄屏/安卓字体下尤其明显）。
        # 视口尺寸变化时强制内容等宽，横向范围就始终为 0。
        self.scroll.viewport().installEventFilter(self)
        self._sync_content_width()
        outer.addWidget(self.scroll, 1)

    def _sync_content_width(self):
        width = self.scroll.viewport().width()
        if width <= 0:
            return
        if self.content.width() != width or self.content.minimumWidth() != width:
            self.content.setFixedWidth(width)
        self.scroll.horizontalScrollBar().setValue(0)

    def eventFilter(self, watched, event):
        if (watched is self.scroll.viewport()
                and event.type() == QEvent.Type.Resize):
            self._sync_content_width()
        return super().eventFilter(watched, event)

    def on_show(self):
        self.build()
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
