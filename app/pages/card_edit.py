# -*- coding: utf-8 -*-
"""pages/card_edit.py - 编辑卡片：富文本工具栏 + 实时预览（移植自浮卡的浮墨编辑）。

一个框，`---` 拆正反；工具栏支持 挖空 / 墨线 / 加粗 / 颜色 / 背景 / 下划线 / 图片 / 清除格式，
下方按复习页同一套 card_render 实时预览，可切换「含答案 / 仅题面」。
"""
from __future__ import annotations

import math
import os
import re
import sys
import time

from PySide6.QtCore import Qt, QTimer, QEvent, QPoint, QPointF, QRectF, QSize
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QKeySequence, QPainter,
                           QPainterPath, QPalette, QPen, QPixmap, QShortcut,
                           QTextImageFormat, QTextBlockFormat, QTextCharFormat,
                           QTextCursor, QGuiApplication)
from PySide6.QtWidgets import (QColorDialog, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QTextEdit, QVBoxLayout, QWidget)

import card_render as CR
import formatting as F
import theme
import widgets as W
from core import DEFAULT_EASE, now_ms, uid
from pages.base import Page, label

OPT_RE = re.compile(r"^([A-Fa-f])[.、．)）]\s*(.+)$")
ANS_RE = re.compile(r"^(?:正确答案|答案)\s*[:：]\s*([A-Fa-f]+)$")


def _ime_px_from_android() -> int:
    """向安卓窗口要输入法高度（物理像素），多来源取最大。

    Qt 的 keyboardRectangle 在安卓上一直是 0；文件桥接又依赖目录一致，
    所以这里直接用 jnius 读。宁可估高一点（格式条略高）也不能估低（被键盘盖住）。
    """
    best = 0
    try:
        from jnius import autoclass
        # 1) Java 端 300ms 轮询维护的静态字段：不依赖文件目录是否一致，最稳。
        try:
            v = int(autoclass("org.kivy.android.FrogLogSystemBars").imeInset)
            if v > 0:
                best = max(best, v)
        except Exception:
            pass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        if activity is None:
            return best
        decor = activity.getWindow().getDecorView()
        # 真实屏幕物理高度（edge-to-edge 下 getRootView 高度也是整屏，但显式取更稳）。
        screen_h = 0
        try:
            dm = autoclass("android.util.DisplayMetrics")()
            activity.getWindowManager().getDefaultDisplay().getRealMetrics(dm)
            screen_h = int(dm.heightPixels)
        except Exception:
            screen_h = int(decor.getRootView().getHeight())
        # 2) Type.ime() 插入量
        try:
            insets = decor.getRootWindowInsets()
            if insets is not None:
                v = int(insets.getInsets(autoclass(
                    "android.view.WindowInsets$Type").ime()).bottom)
                if v > 0:
                    best = max(best, v)
        except Exception:
            pass
        # 3) 兜底：可见区域底部到真实屏幕底的距离 = 键盘盖住的高度
        try:
            Rect = autoclass("android.graphics.Rect")
            r = Rect()
            decor.getWindowVisibleDisplayFrame(r)
            diff = screen_h - int(r.bottom)
            if screen_h > 0 and diff > screen_h * 0.12:
                best = max(best, diff)
        except Exception:
            pass
    except Exception:
        return 0
    return best


def _bar_icon(kind: str, color: str | None = None) -> QIcon:
    """功能条的矢量小图标：18×18 逻辑像素，2 倍图，线条风格。"""
    color = color or W.T["ink2"]
    s = 18
    pm = QPixmap(s * 2, s * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(QColor(color), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    def text(t, px=12, bold=True):
        f = QFont(theme.FONT)
        f.setPixelSize(px)
        f.setBold(bold)
        p.setFont(f)
        p.drawText(QRectF(0, 0, s, s), Qt.AlignCenter, t)

    if kind == "image":
        p.drawRoundedRect(QRectF(2.6, 3.8, 12.8, 10.4), 2.0, 2.0)
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(5.2, 6.0, 2.4, 2.4))
        p.setBrush(Qt.NoBrush)
        path = QPainterPath()
        path.moveTo(3.6, 13.2)
        path.lineTo(7.4, 8.8)
        path.lineTo(10.0, 11.8)
        path.lineTo(12.0, 9.8)
        path.lineTo(14.6, 13.2)
        p.drawPath(path)
    elif kind == "line":
        p.setPen(QPen(QColor(color), 1.7, Qt.SolidLine, Qt.RoundCap))
        for x0 in (3.0, 8.0, 13.0):
            p.drawLine(QPointF(x0, 9.0), QPointF(x0 + 2.4, 9.0))
    elif kind == "bold":
        text("B", 13, True)
    elif kind == "size":
        text("Aa", 11, False)
    elif kind == "cloze":
        # 括号里放一个实心长方形（填空位）：整体放大到占满图标格
        p.save()
        p.translate(9.0, 9.0)
        p.scale(1.45, 1.45)
        p.translate(-9.0, -9.0)
        p.setPen(QPen(QColor(color), 1.3, Qt.SolidLine, Qt.RoundCap))
        left = QPainterPath()
        left.moveTo(4.9, 6.2)
        left.cubicTo(3.6, 7.4, 3.6, 10.6, 4.9, 11.8)
        p.drawPath(left)
        right = QPainterPath()
        right.moveTo(13.1, 6.2)
        right.cubicTo(14.4, 7.4, 14.4, 10.6, 13.1, 11.8)
        p.drawPath(right)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(5.6, 7.3, 6.8, 3.4), 0.9, 0.9)
        p.setBrush(Qt.NoBrush)
        p.restore()
    elif kind == "multi":
        # 虚线选区框（划选）
        pen = QPen(QColor(color), 1.3, Qt.DashLine, Qt.RoundCap)
        pen.setDashPattern([2.2, 1.8])
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(3.2, 4.4, 11.6, 9.2), 1.6, 1.6)
        p.setPen(QPen(QColor(color), 1.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(6.4, 9.0), QPointF(11.6, 9.0))
    elif kind == "more":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        for cx in (4.6, 9.0, 13.4):
            p.drawEllipse(QRectF(cx - 1.25, 7.75, 2.5, 2.5))
    elif kind == "clear":
        # 橡皮擦：斜放的圆角块 + 分色带 + 擦痕
        p.save()
        p.translate(9.0, 8.6)
        p.rotate(-38)
        p.setPen(QPen(QColor(color), 1.5, Qt.SolidLine, Qt.RoundCap))
        p.drawRoundedRect(QRectF(-5.0, -2.9, 10.0, 5.8), 1.6, 1.6)
        p.drawLine(QPointF(-1.4, -2.9), QPointF(-1.4, 2.9))
        p.restore()
        p.setPen(QPen(QColor(color), 1.3, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(3.4, 15.0), QPointF(14.6, 15.0))
    elif kind in ("undo", "redo"):
        p.save()
        if kind == "redo":
            p.translate(s, 0)
            p.scale(-1, 1)
        path = QPainterPath()
        path.moveTo(8.0, 6.4)
        path.lineTo(12.6, 6.4)
        path.cubicTo(15.4, 6.6, 15.4, 11.4, 12.2, 12.6)
        p.drawPath(path)
        tri = QPainterPath()
        tri.moveTo(3.8, 6.4)
        tri.lineTo(8.0, 3.8)
        tri.lineTo(8.0, 9.0)
        tri.closeSubpath()
        p.fillPath(tri, QColor(color))
        p.restore()
    p.end()
    return QIcon(pm)


class _SelOverlay(QWidget):
    """挖空下划线 + 划选细边框：画在正文之上，透明、不吃鼠标。"""

    CLOZE_LINE = "#FF4D1A"     # 醒目的橘红（不再跟主题/模板）
    SELECT_BLUE = "#12A5FF"    # 醒目的天蓝

    def __init__(self, editor, page):
        super().__init__(editor.viewport())
        self._page = page
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setGeometry(0, 0, editor.viewport().width(), editor.viewport().height())

    def paintEvent(self, e):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, False)
            # 1) 挖空：2px 橘红下划线
            clozes = self._page._cloze_rects()
            if clozes:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(self.CLOZE_LINE))
                for x, y, w, h in clozes:
                    p.drawRect(QRectF(x, y + h - 2.0, w, 2.0))
            # 2) 划选：只画天蓝细边框，不铺浅底色、不碰原生选区。
            rects = self._page._multi_rects()
            if self._page.multi_mode:
                rects = rects + self._page._drag_rects()
            if rects:
                p.setRenderHint(QPainter.Antialiasing, True)
                p.setPen(QPen(QColor(self.SELECT_BLUE), 1.0))
                p.setBrush(Qt.NoBrush)
                for x, y, w, h in rects:
                    p.drawRect(QRectF(x - 0.5, y + 0.5, w + 1.0, max(1.0, h - 1.0)))
        except Exception:
            # 覆盖层只是装饰：任何异常都不能让主界面崩掉。
            pass
        finally:
            p.end()


class CardEditPage(Page):
    # 正文是 QTextEdit：页面级触摸滚动手势会抢走长按/拖选，这里只保留鼠标拖拽滚动
    TOUCH_SCROLL = False

    def __init__(self, app, card_id: str | None = None, deck_id: str | None = None,
                 group: str | None = None):
        self.card_id = card_id
        self.deck_id = deck_id
        self.group = group
        self.is_new = not card_id
        self._origin_new = not card_id      # 从「新建」进来的页面，返回一律回卡包
        super().__init__(app)

    # ------------------------------------------------------------ 构建
    def build(self):
        super().build()
        if self.is_new:
            self.card = self._blank_card()
        else:
            self.card = self.store.card(self.card_id)
            if not self.card:
                self.app.toast("卡片不存在")
                self.app.go_back()
                return
        if not hasattr(self, "_mode"):
            self._mode = "edit"
        if not hasattr(self, "_shown_masks"):
            self._shown_masks = set()
        self._multi_sel: list[tuple[int, int]] = []   # 划选收进来的范围
        self._multi_hist: list[list] = []             # 划选范围的撤销栈
        if not hasattr(self, "_saved_new"):
            self._saved_new = False                   # 新建卡保存后：按钮变「继续新建」
        self._multi_future: list[list] = []           # 划选范围的重做栈
        self.multi_mode = False
        self._drag_anchor = None                      # 划选时按下的字符位置
        self._drag_range = None                       # 划选时正在拖的范围
        self._reveal = True
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._refresh_preview)

        # 编辑/预览页跟随卡片模板配色：整页用模板背景色，卡片和工具栏用白色，
        # 强调色用模板自带的主色。这样切换模板时整页颜色一起变，不会出现多种底色。
        self._ui_tokens = self._template_tokens()
        W.set_tokens(self._ui_tokens)
        try:
            self.app.set_chrome_bg(CR.palette(self._template_key())["page"])
        except Exception:
            pass

        # ---------------- 顶栏 ----------------
        self.text = QTextEdit()
        # 让触摸走 Qt 的「合成鼠标」路径：否则部分安卓机型上 QTextEdit 直接吞掉
        # Touch 事件，长按/拖选都不触发（表现为选区选不了、划选功能没反应）。
        self.text.setAttribute(Qt.WA_AcceptTouchEvents, False)
        self.text.viewport().setAttribute(Qt.WA_AcceptTouchEvents, False)
        self.text.setAcceptRichText(True)
        self.text.setPlaceholderText("写问题…\n---\n写答案…\n\n选中文字后用底部格式栏加格式")
        pal = self._pal()
        F.load_inline_html(self.text, self._compose(self.card),
                           front=pal.get("mask") or pal["label"],
                           back=pal.get("amask") or pal["alabel"])
        self._apply_line_spacing(124)
        # 载入本身不进撤销栈：打开卡片时撤销/重做都是灰的
        self.text.document().clearUndoRedoStacks()
        # 键盘弹起时卡片要能缩得足够矮，给格式条留出完整空间（不被键盘盖住）。
        self.text.setMinimumHeight(160)
        self.text.setStyleSheet(
            f"QTextEdit{{font-size:17px;line-height:170%;padding:8px 4px;"
            f"background:{W.T['panel']};border:none;border-radius:12px;}}")
        # 选中底色统一成「划词」用的天蓝：和页面上画的标记同色，拖选时就是颜色标记
        tp = self.text.palette()
        tp.setColor(QPalette.Highlight, QColor(18, 165, 255, 90))
        tp.setColor(QPalette.HighlightedText, QColor(W.T["ink"]))
        self.text.setPalette(tp)
        W.shadow(self.text, radius=22, alpha=26, dy=0)
        self.text.textChanged.connect(lambda: self._preview_timer.start(250))

        # 顶栏固定在滚动区上方：与正文共用 body 布局时会被它的上边距/间距撑出一条空白。
        self.set_band(self._topbar())

        # ---------------- 编辑区 ----------------
        self.edit_area = QWidget()
        el = QVBoxLayout(self.edit_area)
        el.setContentsMargins(20, 0, 20, 24)
        el.setSpacing(6)
        el.addWidget(self.text, 1)

        old_bar = getattr(self, "bottom_bar", None)
        if old_bar is not None:
            old_bar.hide()
            old_bar.deleteLater()
        self.bottom_bar = self._bottom_tools()
        W.shadow(self.bottom_bar, radius=18, alpha=24, dy=0)
        # 格式条浮在编辑卡片下方；键盘弹出时，两者一起上移并缩短卡片。
        self.bottom_bar.setParent(self)
        self.bottom_bar.hide()
        im = QGuiApplication.inputMethod()
        if im is not None and not getattr(self, "_kb_hooked", False):
            im.keyboardRectangleChanged.connect(self._place_bottom_bar)
            im.visibleChanged.connect(self._place_bottom_bar)
            self._kb_hooked = True
        if not hasattr(self, "_ime_timer"):
            # 安卓上 Qt 拿不到键盘矩形，Java 会把键盘高度写进私有目录，这里定时读
            self._ime_timer = QTimer(self)
            self._ime_timer.setInterval(250)
            self._ime_timer.timeout.connect(self._place_bottom_bar)
        self.add(self.edit_area)
        if hasattr(self, "body"):
            # 顶栏与内容之间留一点呼吸：编辑/预览两态共用同一个上边距，起始高度一致
            self.body.setContentsMargins(0, 10, 0, 0)
            self.body.setSpacing(0)

        # 划词的底色画在正文之上（透明、不吃鼠标）
        self._sel_overlay = _SelOverlay(self.text, self)
        self._sel_overlay.raise_()
        # 长按只选中一个字/词（Qt 在中文里会把「一整句」当一个词，必须自己收回来），
        # 再用蓝色手柄扩选。
        self._lp_press = None
        self._text_focus_policy = self.text.focusPolicy()
        self._lp_auto = None          # 长按自动选中的那一个字/词
        self._lp_guard = False        # 长按后短暂保护：把 Qt 扩出来的一大段收回去
        self._lp_clamping = False
        self._lp_timer = QTimer(self)
        self._lp_timer.setSingleShot(True)
        self._lp_timer.timeout.connect(self._select_word_at_press)
        self._lp_guard_timer = QTimer(self)
        self._lp_guard_timer.setSingleShot(True)
        self._lp_guard_timer.timeout.connect(self._end_lp_guard)
        # 长按在 Qt 里可能晚于我们触发，再补两次收敛，保证落点是一个字/词
        self._lp_reclamp = QTimer(self)
        self._lp_reclamp.setSingleShot(True)
        self._lp_reclamp.timeout.connect(self._select_word_at_press)
        # 「挖空」并进浮动条：桌面用标准右键菜单；安卓用原生选中浮条（见 deploy 脚本）
        self.text.setContextMenuPolicy(Qt.CustomContextMenu)
        self.text.customContextMenuRequested.connect(self._text_menu)
        self.text.installEventFilter(self)
        self.text.viewport().installEventFilter(self)
        self.text.selectionChanged.connect(self._on_selection_changed)
        self.text.selectionChanged.connect(self._refresh_overlay)
        self.text.verticalScrollBar().valueChanged.connect(self._refresh_overlay)
        self.text.textChanged.connect(self._refresh_overlay)
        # 安卓选中浮条里的「挖空」按钮 → 私有目录写命令 → 这里轮询执行
        self._start_action_poll()

        # ---------------- 预览区 ----------------
        self.preview_area = QWidget()
        pl = QVBoxLayout(self.preview_area)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(0)
        self.preview_host = QWidget()                 # 不再套一层卡片（去掉外面的边框）
        self.preview_body = QVBoxLayout(self.preview_host)
        self.preview_body.setContentsMargins(0, 0, 0, 0)
        self.preview_body.setSpacing(0)
        pl.addWidget(self.preview_host, 1)
        self.add(self.preview_area)
        self._refresh_preview()

        self._install_shortcuts()
        self._apply_mode()

    def _apply_line_spacing(self, pct: int = 124):
        """行间距：默认 100% 偏挤，稍微放大一点（不影响存盘）。"""
        doc = self.text.document()
        cur = QTextCursor(doc)
        cur.select(QTextCursor.Document)
        bf = QTextBlockFormat()
        bf.setLineHeight(float(pct), 1)   # 1 = ProportionalHeight
        cur.mergeBlockFormat(bf)

    # ------------------------------------------------------------ 顶栏
    def _topbar(self) -> QWidget:
        """← 编辑/预览 ↶ ↷ ⋯ 保存 —— 对齐浮卡编辑器顶栏。"""
        row = QWidget()
        self.top_row = row
        lay = QHBoxLayout(row)
        lay.setContentsMargins(20, 4, 20, 0)
        lay.setSpacing(4)

        back = W.BackButton(34)
        back.clicked.connect(self._back)
        lay.addWidget(back)
        lay.addWidget(self._mode_segment(compact=True))

        lay.addStretch(1)

        self.tpl_btn = QPushButton("更换模板")
        self.tpl_btn.setCursor(Qt.PointingHandCursor)
        self.tpl_btn.setFixedHeight(28)
        self.tpl_btn.setToolTip("换一套卡片皮肤（应用到当前卡包）")
        self.tpl_btn.setStyleSheet(
            f"QPushButton{{background:{W.T['paper2']};color:{W.T['ink']};border:none;"
            f"border-radius:14px;font-size:13px;padding:0 12px;}}"
            f"QPushButton:hover{{background:{W.T['brand_soft']};color:{W.T['brand']};}}")
        self.tpl_btn.clicked.connect(self._open_templates)
        lay.addWidget(self.tpl_btn)
        self.tpl_btn.setVisible(False)

        save = QPushButton("保存")
        save.setCursor(Qt.PointingHandCursor)
        save.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;color:{W.T['brand']};"
            f"font-size:14.5px;font-weight:700;padding:0 4px;}}"
            f"QPushButton:hover{{color:{W.T['brand2']};}}")
        save.clicked.connect(self._save_clicked)
        lay.addWidget(save)
        self.save_btn = save

        return row

    def _open_templates(self):
        """更换模板：先静默保存草稿，再跳到模板页面（点一下即时换肤）。"""
        deck_id = (self.card or {}).get("deck_id")
        if not deck_id:
            return
        self._persist()
        # 让「返回」回到这张卡（新建的卡也算），而不是又开一张空卡
        self.app._cur_spec = ("card_edit", {"card_id": self.card.get("id"),
                                            "deck_id": deck_id,
                                            "group": self.group})
        self.app.show_page("templates", deck_id=deck_id)

    # ------------------------------------------------------------ 底部工具栏
    def _bottom_tools(self) -> QWidget:
        """一行图标条：六个格式按钮等宽铺开，右侧分隔线后是撤销/重做。"""
        bar = QFrame()
        bar.setObjectName("bottomTools")
        bar.setFixedHeight(52)
        bar.setStyleSheet(
            f"QFrame#bottomTools{{background:{W.T['panel']};"
            f"border:1px solid {W.T['line']};border-radius:14px;}}")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(2)

        for kind, tip, fn in [
            ("multi", "划选：拖过文字用细框标记，多处可累积；再点挖空统一挖空", self._toggle_multi),
            ("cloze", f"挖空（{F.FORMAT_SHORTCUTS['cloze']}）", self._fmt_cloze),
            ("line", "插入墨线 ---", self._fmt_inkline),
            ("bold", f"加粗（{F.FORMAT_SHORTCUTS['bold']}）", self._fmt_bold),
            ("image", "插入图片", self._fmt_image),
            ("clear", f"清除格式（{F.FORMAT_SHORTCUTS['clear']}）", self._fmt_clear),
        ]:
            b = self._icon_btn(kind, tip, fn)
            if kind == "multi":
                b.setCheckable(True)
                self.multi_btn = b
            lay.addWidget(b, 1)

        lay.addSpacing(6)
        lay.addWidget(self._vsep())
        lay.addSpacing(6)

        self.undo_btn = self._icon_btn("undo", "撤销", self._undo)
        self.redo_btn = self._icon_btn("redo", "重做", self._redo)
        lay.addWidget(self.undo_btn, 1)
        lay.addWidget(self.redo_btn, 1)
        self.text.undoAvailable.connect(lambda _=False: self._refresh_undo_btns())
        self.text.redoAvailable.connect(lambda _=False: self._refresh_undo_btns())
        self._refresh_undo_btns()
        return bar

    @staticmethod
    def _vsep() -> QFrame:
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setFixedHeight(18)
        sep.setStyleSheet(f"background:{W.T['line']};border:none;")
        return sep

    def _icon_btn(self, kind: str, tip: str, fn) -> QPushButton:
        b = QPushButton()
        b.setIcon(_bar_icon(kind))
        b.setIconSize(QSize(20, 20))
        b.setCursor(Qt.PointingHandCursor)
        b.setFocusPolicy(Qt.NoFocus)
        b.setFixedHeight(36)
        b.setToolTip(tip)
        b.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;padding:0;}}"
            f"QPushButton:hover{{background:{W.T['paper2']};border-radius:7px;}}"
            f"QPushButton:checked{{background:{W.T['brand_soft']};border-radius:7px;}}")
        b.clicked.connect(lambda _=False, f=fn: self._bar_action(f))
        return b

    def _bar_action(self, fn):
        """底部条按钮：执行完把焦点还给正文，别让划选/光标被打断。"""
        fn()
        if self._mode == "edit":
            self.text.setFocus()
            self._show_bottom(True)
            self._refresh_overlay()

    # ------------------------------------------------------------ 模式切换
    def _mode_segment(self, compact: bool = False) -> QWidget:
        seg = QWidget()
        seg.setObjectName("segMode")
        seg.setStyleSheet(
            f"QWidget#segMode{{background:{W.T['paper2']};border-radius:15px;}}"
            f"QPushButton#chip{{background:transparent;color:{W.T['ink2']};border:none;"
            f"font-size:13px;border-radius:12px;padding:0 14px;}}"
            f"QPushButton#chip:hover{{color:{W.T['brand']};}}"
            f"QPushButton#chip[on=\"true\"]{{background:{W.T['panel']};"
            f"color:{W.T['brand']};font-weight:700;}}")
        lay = QHBoxLayout(seg)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        self.mode_chips = {}
        for key, name in (("edit", "编辑"), ("preview", "预览")):
            chip = W.Chip(name, on=(self._mode == key))
            if compact:
                chip.setFixedHeight(26)
            chip.clicked.connect(lambda _, k=key: self._set_mode(k))
            lay.addWidget(chip)
            self.mode_chips[key] = chip
        return seg

    def _set_mode(self, key: str):
        if key == self._mode:
            return
        self._mode = key
        if key == "edit" and getattr(self, "_saved_new", False):
            self._saved_new = False
            if hasattr(self, "save_btn"):
                self.save_btn.setText("保存")
        for k, chip in self.mode_chips.items():
            chip.set_on(k == key)
        self._apply_mode()
        if key == "preview":
            self._refresh_preview()

    def _apply_mode(self):
        editing = self._mode == "edit"
        if hasattr(self, "tpl_btn"):
            self.tpl_btn.setVisible(not editing)
        if hasattr(self, "edit_area"):
            self.edit_area.setVisible(editing)
        if hasattr(self, "preview_area"):
            self.preview_area.setVisible(not editing)
        if not editing:
            if hasattr(self, "bottom_bar"):
                self.bottom_bar.hide()
        else:
            # 编辑态格式条常驻：不依赖正文焦点，键盘弹出/收起的瞬间也不会消失。
            self._show_bottom(True)
            # 键盘收起后页面高度会变，补一次排版，卡片高度才不会被旧值压矮
            QTimer.singleShot(0, self._place_bottom_bar)
            QTimer.singleShot(120, self._place_bottom_bar)

    # ------------------------------------------------------------ 划选 / 事件
    def eventFilter(self, obj, ev):
        text = getattr(self, "text", None)
        if obj is text:
            if ev.type() == QEvent.FocusIn:
                self._show_bottom(True)
            elif ev.type() == QEvent.FocusOut:
                # 编辑态格式条常驻：安卓键盘弹出时正文可能收到一次 FocusOut，
                # 若在这里隐藏，键盘起来后条就再也不出现（这正是「有键盘时看不到」的原因）。
                if self._mode != "edit":
                    self._show_bottom(False)
        elif text is not None and obj is text.viewport():
            if ev.type() == QEvent.MouseButtonPress:
                if ev.button() == Qt.LeftButton:
                    pos = ev.position().toPoint()
                    self._lp_press = pos
                    self._lp_auto = None
                    if self.multi_mode:
                        # 划选完全不碰 QTextEdit 的光标/选区：不出现光标、原生选中底色
                        # 和安卓选区手柄，避免它们在部分机型上崩溃。
                        self._drag_anchor = self._pos_under(pos)
                        self._drag_range = None
                        self._refresh_overlay()
                        return True
                    self._lp_guard = True
                    self._lp_guard_timer.start(1100)
                    self._lp_timer.start(600)
            elif ev.type() == QEvent.MouseMove:
                pos = ev.position().toPoint()
                if self.multi_mode:
                    if (ev.buttons() & Qt.LeftButton) and self._drag_anchor is not None:
                        now = self._pos_under(pos)
                        a, b = sorted((self._drag_anchor, now))
                        self._drag_range = (a, b) if b > a else None
                        self._refresh_overlay()
                        return True
                elif (self._lp_press is not None
                        and (pos - self._lp_press).manhattanLength() > 8):
                    # 用户主动拖了：不再自动收敛，交给拖选手柄
                    self._lp_timer.stop()
                    self._lp_reclamp.stop()
                    self._lp_guard = False
            elif ev.type() == QEvent.MouseButtonRelease:
                if self.multi_mode:
                    if self._drag_range:
                        self._collect_multi(span=self._drag_range)
                    self._drag_range = None
                    self._drag_anchor = None
                    self._refresh_overlay()
                    return True
                self._lp_timer.stop()
                self._lp_reclamp.stop()
                self._lp_guard = False
            elif ev.type() == QEvent.Resize:
                self._refresh_overlay()
        return super().eventFilter(obj, ev)

    # ------------------------------------------------------------ 长按 = 一个字/词
    def _pos_under(self, viewport_pos) -> int:
        return self.text.cursorForPosition(viewport_pos).position()

    def _select_word_at_press(self):
        """长按：只选光标下的一个字/词，手柄再往外拖。"""
        pos = getattr(self, "_lp_press", None)
        if pos is None or self._mode != "edit":
            return
        # 保护期结束后的补火不再强行改选区（用户可能已经在拖手柄了）
        if not getattr(self, "_lp_guard", False) and self._lp_auto is not None:
            return
        # 保护期内反复收敛：Qt 的整句选区可能比我们晚出来
        if getattr(self, "_lp_guard", False):
            self._lp_reclamp.start(350)
        a, b = F.word_span_at(self.text.document().toPlainText(),
                              self._pos_under(pos))
        if b <= a:
            return
        cur = self.text.textCursor()
        if cur.hasSelection() and (cur.selectionStart(), cur.selectionEnd()) == (a, b):
            self._lp_auto = (a, b)
            return
        c = QTextCursor(self.text.document())
        c.setPosition(a)
        c.setPosition(b, QTextCursor.KeepAnchor)
        self.text.setTextCursor(c)
        self._lp_auto = (a, b)

    def _on_selection_changed(self):
        """长按后 Qt 会把中文整句当成一个词选中：这里收回成一个字/词。

        用户自己拖手柄扩选时（move>8 已关掉 guard）不再干预。
        """
        if not getattr(self, "_lp_guard", False) or self._lp_clamping:
            return
        pos = getattr(self, "_lp_press", None)
        if pos is None:
            return
        cur = self.text.textCursor()
        if not cur.hasSelection():
            return
        a, b = F.word_span_at(self.text.document().toPlainText(),
                              self._pos_under(pos))
        if b <= a:
            return
        s, e = cur.selectionStart(), cur.selectionEnd()
        if (s, e) == (a, b) or (e - s) <= max(1, b - a):
            return
        self._lp_clamping = True
        try:
            c = QTextCursor(self.text.document())
            c.setPosition(a)
            c.setPosition(b, QTextCursor.KeepAnchor)
            self.text.setTextCursor(c)
            self._lp_auto = (a, b)
        finally:
            self._lp_clamping = False

    def _end_lp_guard(self):
        self._lp_guard = False

    def _show_bottom(self, on: bool):
        """编辑模式下格式条常驻在可见区底部（参考图 2 / 图 4）。

        以前跟着正文焦点忽隐忽现：键盘一弹、焦点一动条就没了，看起来像"没生效"。
        """
        bar = getattr(self, "bottom_bar", None)
        if bar is None:
            return
        if self._mode != "edit":
            bar.hide()
            return
        if not bar.isVisible():
            bar.show()
        if hasattr(self, "_ime_timer"):
            self._ime_timer.start()
        self._place_bottom_bar()
        self._refresh_overlay()

    @staticmethod
    def _read_ime_px() -> int | None:
        """键盘高度（物理像素）：先直接问安卓窗口，再退回 Java 写的文件。

        返回 None 表示「没有拿到任何权威值」；返回 0 表示 Java/文件明确说
        当前没有键盘。两者要分开，否则键盘收起时会被误判成「有键盘」。
        """
        try:
            v = _ime_px_from_android()
            if v > 0:
                return v
        except Exception:
            pass
        cands = []
        for key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
            d = os.environ.get(key)
            if d:
                cands.append(d)
                cands.append(os.path.dirname(d))
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cands.append(here)
        cands.append(os.path.dirname(here))
        try:
            with open("/proc/self/cmdline", "rb") as f:
                pkg = f.read().split(b"\x00")[0].decode("utf-8", "ignore").strip()
            if pkg and "/" not in pkg:
                cands.append(f"/data/user/0/{pkg}/files")
        except Exception:
            pass
        for d in cands:
            if not d:
                continue
            try:
                with open(os.path.join(d, "froglog_ime.txt"), "r") as f:
                    return max(0, int((f.read() or "0").strip() or 0))
            except Exception:
                continue
        return None

    def _ime_geometry(self):
        """返回 (键盘高度, 键盘上沿 y)，逻辑像素；没有键盘时返回 (0, None)。"""
        H = self.height()
        dpr = self.devicePixelRatioF() or 1.0
        raw_h, raw_y = 0.0, 0.0
        kb_visible = False
        try:
            im = QGuiApplication.inputMethod()
            if im is not None:
                kb_visible = bool(im.isVisible())
                kb = im.keyboardRectangle()
                if kb is not None and kb.height() > 0:
                    raw_h, raw_y = float(kb.height()), float(kb.y())
        except Exception:
            pass
        file_h = None
        if raw_h <= 0:
            try:
                file_h = self._read_ime_px()
            except Exception:
                file_h = None
            if file_h is not None:
                raw_h = float(file_h)
        # 只有在「完全拿不到权威高度」且确实在 Android 上时才估算；
        # Java 明确写 0（键盘已收起）时不能估，否则正文会被压扁。
        if raw_h <= 0 and file_h is None and kb_visible and self._is_android():
            raw_h = float(H) * 0.45
        if raw_h <= 0:
            return 0, None
        # 不同平台/版本报物理像素或逻辑像素，取落在合理区间（屏高 15%~70%）的那个
        cands = [raw_h, raw_h / dpr]
        kb_h = next((c for c in cands if H * 0.15 < c < H * 0.70), None)
        if kb_h is None:
            kb_h = min(cands, key=lambda c: abs(c - H * 0.35))
        kb_h = int(round(kb_h))
        top = None
        if raw_y > 0:
            want = H - kb_h
            ky = min([raw_y, raw_y / dpr], key=lambda c: abs(c - want))
            if abs(ky - want) < H * 0.15:
                top = int(round(ky))
        return kb_h, top

    @staticmethod
    def _is_android() -> bool:
        return (sys.platform == "android"
                or bool(os.environ.get("ANDROID_PRIVATE")
                        or os.environ.get("ANDROID_ARGUMENT")))

    def _place_bottom_bar(self, *_):
        """无键盘时格式条贴近页面底部；有键盘时贴到键盘上沿，正文随之缩短。"""
        bar = getattr(self, "bottom_bar", None)
        if bar is None or getattr(self, "_placing_bottom", False):
            return
        # 编辑态任何一次重排（键盘显隐、窗口尺寸变化）都保证格式条在场。
        if self._mode == "edit" and not bar.isVisible():
            bar.show()
        if not bar.isVisible():
            return
        self._placing_bottom = True
        try:
            h = bar.height()
            gap = 5
            # 输入法自带的工具条（表情/剪贴板那一行）不一定算进 ime insets，
            # 只贴键盘上沿会正好被它盖住。这里再额外抬高一段，让格式条完整可见；
            # 正文也随之下边距变大、缩短，给格式条留出位置。
            toolbar_lift = 56 if self._is_android() else 0
            # 键盘收起：格式条离页面底 12px，编辑卡片撑满上方空间，不留大片空白。
            top = self.height() - h - 8
            try:
                kb_h, kb_top = self._ime_geometry()
                if kb_h > 0:
                    if kb_top is None:
                        # 窗口是 edge-to-edge，页面底边就是屏幕底，键盘上沿 = 页面高 - 键盘高。
                        kb_top = self.height() - kb_h
                    top = kb_top - h - gap - toolbar_lift
            except Exception:
                pass
            top = max(8, min(top, self.height() - h - 8))

            # 编辑卡片底边 = 格式条顶边 - 8px。这个布局中卡片底边正好
            # 等于页面高度减去 edit_area 的下边距，因此键盘弹出时同步缩短卡片。
            lay = self.edit_area.layout()
            margins = lay.contentsMargins()
            bottom = max(8, self.height() - (top - gap))
            if margins.bottom() != bottom:
                lay.setContentsMargins(margins.left(), margins.top(), margins.right(), bottom)
                lay.activate()
                self.body.activate()

            # 格式条与编辑卡片严格同宽、左右对齐。
            pos = self.text.mapTo(self, QPoint(0, 0))
            bar.setGeometry(pos.x(), top, max(1, self.text.width()), h)
            bar.raise_()
        finally:
            self._placing_bottom = False

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_bottom_bar()

    def _undo(self):
        """撤销：优先撤销最近一次划选范围的增删，其次撤销正文编辑。"""
        if self.multi_mode and self._multi_hist:
            self._multi_future.append(list(self._multi_sel))
            self._multi_sel = self._multi_hist.pop()
            self._paint_multi()
            self._refresh_undo_btns()
            return
        self.text.undo()

    def _redo(self):
        if self.multi_mode and self._multi_future:
            self._multi_hist.append(list(self._multi_sel))
            self._multi_sel = self._multi_future.pop()
            self._paint_multi()
            self._refresh_undo_btns()
            return
        self.text.redo()

    def _refresh_undo_btns(self):
        u = getattr(self, "undo_btn", None)
        r = getattr(self, "redo_btn", None)
        if u is None or r is None:
            return
        doc = self.text.document()
        u.setEnabled(bool(self._multi_hist) or doc.isUndoAvailable())
        r.setEnabled(bool(self._multi_future) or doc.isRedoAvailable())

    def _apply_multi_visuals(self):
        """划选时不显示光标/原生选中底色，只用覆盖层的细框表示选区。

        之前用 setCursorWidth(0) + 透明选中底色，部分安卓机型会直接崩；
        改成让输入框失去焦点：系统不画光标，也不会弹原生选区手柄/浮条。
        """
        if not hasattr(self, "text"):
            return
        if self.multi_mode:
            self.text.setFocusPolicy(Qt.NoFocus)
            self.text.clearFocus()
        else:
            self.text.setFocusPolicy(self._text_focus_policy)
            if self._mode == "edit":
                self.text.setFocus()
        self._refresh_overlay()

    def _toggle_multi(self):
        self.multi_mode = not self.multi_mode
        btn = getattr(self, "multi_btn", None)
        if btn is not None:
            btn.setChecked(self.multi_mode)
        if not self.multi_mode:
            self._multi_sel.clear()
            self._multi_hist.clear()
            self._multi_future.clear()
            self.app.toast("已退出划选")
        else:
            # 清掉进入划选前的普通选区，避免出现光标和原生选中底色。
            self._sink_cursor(self.text.textCursor().position())
            self.app.toast("划选：拖过文字用细框标记，再点挖空")
        self._apply_multi_visuals()
        self._paint_multi()
        self._refresh_undo_btns()
        if self._mode == "edit":
            self._show_bottom(True)

    def _collect_multi(self, toggle: bool = True, span=None):
        """划选一段：新范围若和已有框重叠就取消它们，否则加进来。

        span=(start, end) 是划选拖出来的范围；不传时退回读原生选区。
        """
        if span is None:
            cur = self.text.textCursor()
            if not cur.hasSelection():
                return
            s, e = cur.selectionStart(), cur.selectionEnd()
        else:
            s, e = span
        if e <= s:
            return
        self._multi_hist.append(list(self._multi_sel))
        self._multi_future.clear()
        # 只有「整段都落在某个已有的框里」才算取消；跨出框外的是在扩大选区
        covered = any(a <= s and e <= b for a, b in self._multi_sel)
        hit = [r for r in self._multi_sel if r[0] < e and s < r[1]]
        if toggle and covered:
            # 再划一次已有的框 = 只取消被划到的那部分，其它框保持不动
            left: list[tuple[int, int]] = []
            for a, b in self._multi_sel:
                if not (a < e and s < b):
                    left.append((a, b))       # 没被划到：原样保留
                    continue
                if a < s:                     # 划到框的右半段：留下左半段
                    left.append((a, s))
                if e < b:                     # 划到框的左半段：留下右半段
                    left.append((e, b))
            self._multi_sel = sorted(r for r in left if r[1] > r[0])
            self._paint_multi()
            self._refresh_undo_btns()
            self.app.toast("已取消划选的这段")
            return
        rs = sorted(self._multi_sel + [(s, e)])
        merged: list[tuple[int, int]] = []
        for a, b in rs:
            # 只合并真正重叠的，首尾相接的保持两个框，便于单独取消
            if merged and a < merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        self._multi_sel = merged
        self._paint_multi()
        self._refresh_undo_btns()

    def _sink_cursor(self, pos: int):
        """收掉当前选区，让下一笔重新选。"""
        c = QTextCursor(self.text.document())
        c.setPosition(pos)
        self.text.setTextCursor(c)

    def _paint_multi(self):
        """划选的范围用细边框圈出来（画在正文上方的透明层里）。"""
        self._refresh_overlay()

    def _rects_for(self, ranges) -> list:
        """把若干字符范围按行拆成矩形（视口坐标）。"""
        out = []
        doc = self.text.document()
        for a, b in ranges:
            block = doc.findBlock(a)
            while block.isValid() and block.position() < b:
                bpos = block.position()
                blk = block.layout()
                if blk is None:
                    block = block.next()
                    continue
                for i in range(blk.lineCount()):
                    line = blk.lineAt(i)
                    ls = bpos + line.textStart()
                    le = ls + line.textLength()
                    s, e = max(a, ls), min(b, le)
                    if e <= s:
                        continue
                    c = QTextCursor(doc)
                    c.setPosition(s)
                    r1 = self.text.cursorRect(c)
                    c.setPosition(e)
                    r2 = self.text.cursorRect(c)
                    left = min(r1.left(), r2.left())
                    right = max(r1.left(), r2.left())
                    out.append((left, r1.top(), max(2.0, right - left), r1.height()))
                block = block.next()
        return out

    def _multi_rects(self) -> list:
        return self._rects_for(self._multi_sel)

    def _drag_rects(self) -> list:
        """划选时正在拖的细框（还没松手、没进 _multi_sel）。"""
        return self._rects_for([self._drag_range]) if self._drag_range else []

    def _cloze_ranges(self) -> list:
        """文档里所有挖空片段的字符范围。"""
        doc = self.text.document()
        out = []
        b = doc.begin()
        while b.isValid():
            it = b.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    cf = frag.charFormat()
                    if cf.property(F.CLOZE_PROP):
                        out.append((frag.position(), frag.position() + frag.length()))
                it += 1
            b = b.next()
        return out

    def _cloze_rects(self) -> list:
        return self._rects_for(self._cloze_ranges())

    def _refresh_overlay(self):
        ov = getattr(self, "_sel_overlay", None)
        if ov is None:
            return
        ov.setGeometry(0, 0, self.text.viewport().width(), self.text.viewport().height())
        ov.update()

    def _ranges(self) -> list[tuple[int, int]]:
        """划选范围 + 当前选区（重叠合并）。"""
        cur = self.text.textCursor()
        rs = list(self._multi_sel)
        if cur.hasSelection():
            rs.append((cur.selectionStart(), cur.selectionEnd()))
        rs.sort()
        out: list[tuple[int, int]] = []
        for a, b in rs:
            if out and a <= out[-1][1]:
                out[-1] = (out[-1][0], max(out[-1][1], b))
            else:
                out.append((a, b))
        return out

    def _sync_multi(self):
        """划选模式下，当前选区先收进框里，再统一处理。"""
        if self.multi_mode:
            cur = self.text.textCursor()
            if cur.hasSelection():
                self._collect_multi(toggle=False)

    def _each_range(self, fn):
        """对每一段（划选或普通选区）执行一次 fn(editor)。"""
        self._sync_multi()
        rs = self._ranges()
        if not rs:
            fn(self.text)
            return
        keep = self.text.textCursor()
        for a, b in rs:
            c = QTextCursor(self.text.document())
            c.setPosition(a)
            c.setPosition(b, QTextCursor.KeepAnchor)
            self.text.setTextCursor(c)
            fn(self.text)
        self.text.setTextCursor(keep)
        self._paint_multi()

    def _apply_fmt_all(self, fmt: QTextCharFormat):
        self._sync_multi()
        rs = self._ranges()
        if not rs:
            self.app.toast("请先选中文字")
            return
        for a, b in rs:
            c = QTextCursor(self.text.document())
            c.setPosition(a)
            c.setPosition(b, QTextCursor.KeepAnchor)
            c.mergeCharFormat(fmt)
        self._paint_multi()

    # ------------------------------------------------------------ 预览
    def _template_key(self) -> str:
        card = getattr(self, "card", None) or {}
        deck = self.store.deck(card.get("deck_id")) or {}
        key = deck.get("template") or self.store.settings.get("default_template") or "sky"
        return key if key in CR.TEMPLATES else "sky"

    def _template_tokens(self) -> dict:
        """由卡片模板派生一套页面配色：模板底色 + 白色卡片 + 模板主色强调。"""
        pal = CR.palette(self._template_key())
        base = dict(theme.theme_tokens(getattr(self.app, "theme_id", theme.DEFAULT_THEME)))
        page = pal["page"]
        fg = pal.get("fg") or base["ink"]
        label = pal.get("label") or base["brand"]
        label2 = pal.get("hlabel") or QColor(label).darker(115).name()
        base.update({
            "page": page,
            "paper": theme._mix(fg, page, 0.94).name(),
            "paper2": theme._mix(fg, page, 0.88).name(),
            "panel": "#FFFFFF",
            "line": theme._mix(fg, "#FFFFFF", 0.85).name(),
            "ink": fg,
            "ink2": theme._mix(fg, "#FFFFFF", 0.45).name(),
            "ink3": theme._mix(fg, "#FFFFFF", 0.65).name(),
            "brand": label,
            "brand2": label2,
            "brand_soft": theme._mix(label, "#FFFFFF", 0.85).name(),
            "deep": page,
        })
        return base

    def paintEvent(self, e):
        # 页面底色直接用卡片模板底色，和系统栏、预览纸张保持同一个颜色。
        # 注意：页面加入窗口后可能先于 build() 收到绘制事件，此时还没有 self.card，
        # 取模板色失败时退回主题纸色，避免在安卓上异常闪退。
        p = QPainter(self)
        try:
            bg = CR.palette(self._template_key())["page"]
        except Exception:
            bg = theme.page_bg_color(getattr(self.app, "theme_id", None)).name()
        p.fillRect(self.rect(), QColor(bg))

    def _preview_header(self) -> QWidget:
        """预览顶部：左侧「更换模板」，右侧当前模板名。"""
        host = QWidget()
        lay = QHBoxLayout(host)
        lay.setContentsMargins(0, 0, 0, 10)
        lay.setSpacing(8)

        change = QPushButton("更换模板")
        change.setCursor(Qt.PointingHandCursor)
        change.setFixedHeight(28)
        change.setToolTip("换一套卡片皮肤（应用到当前卡包）")
        change.setStyleSheet(
            f"QPushButton{{background:{W.T['paper2']};color:{W.T['ink']};border:none;"
            f"border-radius:14px;font-size:13px;padding:0 14px;}}"
            f"QPushButton:hover{{background:{W.T['brand_soft']};color:{W.T['brand']};}}")
        change.clicked.connect(self._open_templates)
        lay.addWidget(change)
        lay.addStretch(1)

        self.tpl_name_label = QLabel(CR.TEMPLATES[self._template_key()]["name"])
        self.tpl_name_label.setObjectName("sub")
        lay.addWidget(self.tpl_name_label)
        return host

    def _refresh_preview(self):
        if not hasattr(self, "preview_host"):
            return
        W.clear_layout(self.preview_body)
        parsed = self._parse()
        front, back = parsed["q"], parsed["a"]
        if not (front or back):
            tip = QLabel("在左侧写点内容，这里实时预览")
            tip.setObjectName("sub")
            tip.setAlignment(Qt.AlignCenter)
            tip.setMinimumHeight(90)
            self.preview_body.addWidget(tip)
            return
        card = dict(self.card)
        card.update(q=front, a=back, type=parsed["type"],
                    options=parsed["options"], answer=parsed["answer"])
        width = max(280, (self.width() or 430) - 32)
        widget = CR.build_cards(card, self._template_key(), self._reveal, width=width,
                                mask_shown=self._shown_masks, on_mask=self._on_mask)
        # 预览铺模板自己的页面底色（和复习页/浮卡一致：蓝底 + 粉/绿卡）
        page = CR.palette(self._template_key())["page"]
        frame = QFrame()
        frame.setObjectName("previewPage")
        frame.setStyleSheet(
            f"QFrame#previewPage{{background:{page};border-radius:0;}}")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(16, 0, 16, 16)
        fl.setSpacing(6)
        fl.addWidget(widget, 0, Qt.AlignTop | Qt.AlignHCenter)
        fl.addStretch(1)
        self.preview_body.addWidget(frame, 1)

    def _on_mask(self, key: str):
        """预览里点一下挖空：揭开 / 盖回去。"""
        if key in self._shown_masks:
            self._shown_masks.discard(key)
        else:
            self._shown_masks.add(key)
        self._refresh_preview()

    # ------------------------------------------------------------ 格式动作
    def _fmt_cloze(self):
        """挖空：当前选区和所有划选框一起挖掉，然后退出划选模式。"""
        was_multi = self.multi_mode
        if was_multi and not self._multi_sel:
            self.app.toast("请先划选要挖空的文字")
            return
        self._each_range(lambda ed: F.apply_cloze(ed, notify=None))
        if was_multi:
            self._toggle_multi()          # 收起划选（清框、开关关掉）
            self.app.toast("已挖空，已退出划选")

    # ------------------------------------------------ 安卓浮条 → 挖空（脚本文桥）
    @staticmethod
    def _private_dirs() -> list[str]:
        """安卓私有目录的候选路径：不同打包方式下 ANDROID_PRIVATE 指向不完全一致。"""
        out = []
        for key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
            d = os.environ.get(key)
            if d:
                out.append(d)
                out.append(os.path.dirname(d))
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        out.append(here)
        out.append(os.path.dirname(here))
        try:
            with open("/proc/self/cmdline", "rb") as f:
                pkg = f.read().split(b"\x00")[0].decode("utf-8", "ignore").strip()
            if pkg and "/" not in pkg:
                out.append(f"/data/user/0/{pkg}/files")
        except Exception:
            pass
        return [d for d in dict.fromkeys(out) if d]

    def _start_action_poll(self):
        """安卓：Qt 原生选中浮条里的「挖空」通过私有目录的命令文件传进来。"""
        if not self._is_android():
            return
        if not hasattr(self, "_action_timer"):
            self._action_timer = QTimer(self)
            self._action_timer.setInterval(120)
            self._action_timer.timeout.connect(self._poll_toolbar_action)
        self._action_timer.start()

    def _poll_toolbar_action(self):
        for d in self._private_dirs():
            p = os.path.join(d, "froglog_action.txt")
            try:
                with open(p, "r", encoding="utf-8") as f:
                    cmd = (f.read() or "").strip()
            except Exception:
                continue
            if not cmd:
                continue
            try:
                fresh = time.time() - os.path.getmtime(p) < 15
            except OSError:
                fresh = False
            try:
                open(p, "w", encoding="utf-8").close()        # 消费掉，避免重复执行
            except Exception:
                pass
            if cmd == "cloze" and fresh:
                self._fmt_cloze_toolbar()
            return

    def _fmt_cloze_toolbar(self):
        """浮条「挖空」：已有选区/划选框就全部挖空，不再缩成其中一个字。"""
        cur = self.text.textCursor()
        if not cur.hasSelection() and not self._multi_sel:
            # 没有现成选区时，才补选落点所在的完整词语/成语。
            pos = getattr(self, "_lp_press", None)
            at = self._pos_under(pos) if pos is not None else cur.position()
            a, b = F.word_span_at(self.text.document().toPlainText(), at)
            if b <= a:
                self.app.toast("这里没有可挖空的文字")
                return
            c = QTextCursor(self.text.document())
            c.setPosition(a)
            c.setPosition(b, QTextCursor.KeepAnchor)
            self.text.setTextCursor(c)
        self._fmt_cloze()

    # ------------------------------------------------------------ 系统浮动条
    def _text_menu(self, pos):
        """长按/右键：用系统标准浮动条，并在末尾追加「挖空」。

        不再自己浮一条工具条压在选区上（会挡住蓝色选择手柄，导致没法调整选区）。
        """
        menu = self._build_text_menu()
        if menu is None:
            return
        self._text_menu_ref = menu        # QMenu.exec 期间保持引用
        menu.exec(self.text.viewport().mapToGlobal(pos))
        self._text_menu_ref = None

    def _build_text_menu(self):
        menu = self.text.createStandardContextMenu()
        if menu is None:
            return None
        menu.addSeparator()
        act = menu.addAction("挖空")
        cur = self.text.textCursor()
        ready = cur.hasSelection()
        if not ready:
            a, b = F.word_span_at(self.text.document().toPlainText(), cur.position())
            ready = b > a
        act.setEnabled(ready)
        act.triggered.connect(self._fmt_cloze)
        return menu

    def _pal(self) -> dict:
        deck = self.store.deck((self.card or {}).get("deck_id")) or {}
        key = deck.get("template") or self.store.settings.get("default_template") or "sky"
        return CR.palette(key if key in CR.TEMPLATES else "sky")

    def _fmt_inkline(self):
        cur = self.text.textCursor()
        cur.insertText("\n---\n")
        self.text.setTextCursor(cur)
        self.text.setFocus()

    def _fmt_bold(self):
        self._each_range(lambda ed: F.apply_bold(ed))

    def _fmt_underline(self):
        self._each_range(lambda ed: F.apply_underline(ed))

    def _fmt_size(self):
        """字号：弹出 小/标准/大/特大，作用到选中（或划选的）文字。"""
        from PySide6.QtWidgets import QMenu
        self._sync_multi()
        if not self._ranges():
            self.app.toast("请先选中要改字号的文字")
            return
        m = QMenu(self)
        t = getattr(self, "_ui_tokens", W.T)
        m.setStyleSheet(
            f"QMenu{{background:{t['panel']};border:1px solid {t['line']};"
            f"border-radius:10px;padding:4px;}}"
            f"QMenu::item{{padding:7px 22px;border-radius:7px;font-size:13.5px;}}"
            f"QMenu::item:selected{{background:{t['brand_soft']};color:{t['brand']};}}")
        for label, pt in (("小", 10.0), ("标准", F.FONT_BASE_PT),
                          ("大", 16.0), ("特大", 20.0)):
            act = m.addAction(label)
            act.triggered.connect(lambda _=False, p=pt: self._set_size(p))
        m.exec(self.bottom_bar.mapToGlobal(self.bottom_bar.rect().topLeft()))

    def _set_size(self, pt: float):
        fmt = QTextCharFormat()
        fmt.setFontPointSize(pt)
        self._apply_fmt_all(fmt)

    def _fmt_color(self):
        rs = self._ranges()
        if not rs:
            self.app.toast("请先选中要上色的文字")
            return
        color = QColorDialog.getColor(self.text.textColor(), self, "选择字体颜色")
        if not color.isValid():
            return
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        self._apply_fmt_all(fmt)

    def _fmt_bg(self):
        rs = self._ranges()
        if not rs:
            self.app.toast("请先选中要加背景的文字")
            return
        color = QColorDialog.getColor(QColor("#FDEDE2"), self, "选择文字背景色")
        if not color.isValid():
            return
        fmt = QTextCharFormat()
        fmt.setBackground(color)
        if color.name().upper() == "#" + F.CLOZE_COLOR:
            fmt.setProperty(F.CLOZE_PROP, 1)
        self._apply_fmt_all(fmt)

    def _fmt_clear(self):
        self._each_range(lambda ed: F.apply_clear(ed))

    def _fmt_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "插入图片", "", "图片 (*.png *.jpg *.jpeg *.gif *.bmp)")
        if not path:
            return
        rel = F.import_media(path)          # 复制进 <数据目录>/media/
        abs_path = F._abs_src(rel)
        fmt = QTextImageFormat()
        fmt.setName(abs_path)
        im = QImage(abs_path)
        if not im.isNull() and im.width() > 0:
            max_w = min(max(120, self.text.viewport().width() - 48), 360)
            scale = min(1.0, max_w / im.width())
            if scale < 1.0:
                fmt.setWidth(max(1, int(im.width() * scale)))
                fmt.setHeight(max(1, int(im.height() * scale)))
        self.text.textCursor().insertImage(fmt)
        self.text.setFocus()
        self.app.toast("已插入图片")

    # ------------------------------------------------------------ 组装 / 解析
    @staticmethod
    def _compose(c: dict) -> str:
        q = c.get("q") or ""
        if c.get("type") == "qa":
            back = c.get("a") or ""
            return f"{q}\n---\n{back}" if back else q
        lines = [q, "---"]
        for i, opt in enumerate(c.get("options") or []):
            lines.append(f"{'ABCDEF'[i]}. {opt}")
        ans = "".join("ABCDEF"[i] for i in sorted(c.get("answer") or []))
        if ans:
            lines.append(f"答案：{ans}")
        if c.get("analysis"):
            lines.append(str(c["analysis"]))
        return "\n".join(lines)

    def _parse(self) -> dict:
        """编辑器 → 卡片字段。结构按纯文本判断，内容保留富文本。"""
        hlines = F.editor_to_inline_html(self.text).split("\n")
        plines = self.text.toPlainText().split("\n")
        n = min(len(hlines), len(plines))
        hlines, plines = hlines[:n], plines[:n]

        sep = next((i for i, p in enumerate(plines) if p.strip() == "---"), None)
        if sep is None:
            front = "\n".join(hlines).strip()
            back_lines, plain_back = [], []
        else:
            front = "\n".join(hlines[:sep]).strip()
            back_lines = hlines[sep + 1:]
            plain_back = plines[sep + 1:]

        opts, answers, analysis = [], [], []
        for hl, pl in zip(back_lines, plain_back):
            s = pl.strip()
            m_opt = OPT_RE.match(s)
            m_ans = ANS_RE.match(s)
            if m_opt:
                body_html = re.sub(r"^\s*[A-Fa-f][.、．)）]\s*", "", hl, count=1)
                opts.append(body_html.strip())
            elif m_ans:
                answers = [ord(ch.upper()) - 65 for ch in m_ans.group(1)]
            elif s:
                analysis.append(hl.strip())

        if opts and answers:
            valid = [i for i in answers if 0 <= i < len(opts)]
            return {"q": front, "a": "",
                    "type": "single" if len(valid) <= 1 else "multi",
                    "options": opts, "answer": sorted(set(valid)),
                    "analysis": "\n".join(analysis).strip()}
        return {"q": front, "a": "\n".join(back_lines).strip(),
                "type": "qa", "options": [], "answer": [],
                "analysis": ""}

    # ------------------------------------------------------------ 保存
    def _blank_card(self) -> dict:
        """新建卡片时用的空壳（还没进 store，保存时才插入）。"""
        deck = self.store.deck(self.deck_id) if self.deck_id else None
        deck = deck or (self.store.decks[0] if self.store.decks else {})
        t = now_ms()
        return {
            "id": uid("c_"),
            "deck_id": deck.get("id") or self.deck_id,
            "group": self.group or (deck.get("groups") or ["未分组"])[0],
            "type": "qa", "q": "", "a": "", "options": [], "answer": [],
            "analysis": "", "tags": [], "created": t, "due": t,
            "interval": 0.0, "reps": 0, "ease": DEFAULT_EASE, "lapses": 0,
            "last_review": None, "suspended": False, "archived": False,
        }

    def _has_content(self) -> bool:
        try:
            p = self._parse()
        except Exception:
            return True
        return bool(p["q"] or p["a"] or p["options"])

    def _back(self):
        """左上角返回。

        从「新建」进来的页面（含保存后的预览、继续新建）：保存后直接回卡包页，
        编辑/预览的切换不算一次导航，所以不会停在上一张卡。
        """
        if getattr(self, "_origin_new", False):
            if self._has_content():
                self._persist()
            deck_id = (self.card or {}).get("deck_id") or self.deck_id
            self.app._nav_back = True
            try:
                if deck_id:
                    self.app.show_page("deck", deck_id=deck_id)
                else:
                    self.app.go_back()
            finally:
                self.app._nav_back = False
            return
        if self.is_new and not self._has_content():
            self.app.go_back()
            return
        self._save_and_back()

    def _persist(self) -> bool:
        """把编辑区内容写回 store（新建时插入），成功返回 True。"""
        try:
            parsed = self._parse()
            c = self.card
            c["q"] = parsed["q"]
            c["a"] = parsed["a"]
            c["type"] = parsed["type"]
            c["options"] = parsed["options"]
            c["answer"] = parsed["answer"]
            c["analysis"] = parsed["analysis"]
            if self.is_new:
                if not (c["q"] or c["a"] or c["options"]):
                    return False
                self.store.cards.append(c)
                d = self.store.deck(c["deck_id"])
                if d is not None:
                    groups = d.setdefault("groups", [])
                    if c["group"] not in groups:
                        groups.append(c["group"])
                    order = d.setdefault("group_order", [])
                    if c["group"] not in order:
                        order.append(c["group"])
                self.store.save()
                self.is_new = False
                self.card_id = c["id"]
                return True
            # 标签不在这个页面改，保留原值
            self.store.save()
            return True
        except Exception as e:
            self.app.toast(f"保存失败：{e}")
            return False

    def _save_clicked(self):
        """顶部「保存」：新建卡保存后停在预览，按钮变「继续新建」。"""
        if getattr(self, "_saved_new", False):
            self._continue_new()
            return
        was_new = self.is_new
        if not self._persist():
            if was_new:
                self.app.toast("写点内容再保存吧")
            return
        if not was_new:
            self.app.go_back()
            return
        # 新建卡保存成功 → 直接看预览
        self._saved_new = True
        if hasattr(self, "save_btn"):
            self.save_btn.setText("继续新建")
        self.app._cur_spec = ("card_edit", {"card_id": self.card.get("id"),
                                            "deck_id": self.card.get("deck_id"),
                                            "group": self.group})
        self._set_mode("preview")
        self.app.toast("已保存，可以继续新建下一张")

    def _continue_new(self):
        """再开一张同卡包/卡组的新卡。"""
        deck_id = self.card.get("deck_id")
        self.app._cur_spec = ("card_edit", {"card_id": self.card.get("id"),
                                            "deck_id": deck_id,
                                            "group": self.group})
        self.app.show_page("card_edit", deck_id=deck_id, group=self.group)

    def _save_and_back(self):
        if not self._persist():
            if self.is_new:
                self.app.toast("写点内容再保存吧")
            return
        self.app.go_back()

    # ------------------------------------------------------------ 快捷键
    def _install_shortcuts(self):
        pairs = [
            ("Ctrl+S", self._save_clicked),
            (F.FORMAT_SHORTCUTS["bold"], self._fmt_bold),
            ("Ctrl+U", self._fmt_underline),
            ("Ctrl+D", self._fmt_cloze),
            ("Ctrl+Shift+C", self._fmt_color),
            ("Ctrl+Shift+H", self._fmt_bg),
            ("Ctrl+Shift+0", self._fmt_clear),
            ("Ctrl+Return", self._fmt_inkline),
        ]
        for keys, fn in pairs:
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(fn)
