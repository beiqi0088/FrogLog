# -*- coding: utf-8 -*-
"""
app.py - 主窗口：手机竖屏单列 + 底部导航 + 页面栈 + Toast
结构对齐浮卡：窗口只做导航装配，页面各自成模块（pages/*.py）。
"""
from __future__ import annotations

import os
import sys
import threading
import time

from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QPainter, QPalette, QPen)
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                               QStackedWidget, QFrame, QLabel, QApplication,
                               QButtonGroup, QDialog, QGraphicsDropShadowEffect,
                               QSizePolicy, QLayout)

import widgets as W
import brand
import theme
import fsrs as FS
from core import Store, now_ms, day_str
from pages.today import TodayPage, AllGroupsPage
from pages.sync import SyncPage
from pages.archive import ArchivePage
from pages.cards import CardsPage
from pages.card_edit import CardEditPage
from pages.sched import SchedPage
from pages.stats import StatsPage
from pages.library import LibraryPage, DeckPage
from pages.search import SearchPage
from pages.review import ReviewPage
from pages.plan import PlanPage
from pages.insights import InsightsPage
from pages.settings import SettingsPage, AppearancePage
from pages.backup import BackupPage
from pages.tools import MemoPage, SplitPage, TemplatesPage

_FAMILY_CACHE: str | None = None
# p4a 的不同 Python 版本里 sys.platform 可能是 android 或 linux；环境变量两种都一致。
_IS_ANDROID = (sys.platform == "android"
               or bool(os.environ.get("ANDROID_PRIVATE")
                       or os.environ.get("ANDROID_ARGUMENT")))
_ANDROID_BOTTOM_PAD = 26   # 点击手势条后使用的底部间距；启动时 Insets=0 也保持这一值


def _write_bar_color_file(hex_str: str | None):
    """把页面底色写进应用私有目录，供 Java 侧读取。

    安卓 15+ 上 setStatusBarColor/setNavigationBarColor 已经不起作用，安全区
    那一条只能靠 Activity 窗口背景来填；而窗口背景必须在 Java 里设置才稳，
    Java 又要知道当前主题色 —— 用文件做一次最简单的桥接，不依赖 jnius 是否可用。
    """
    if not hex_str:
        return
    # 两个环境变量在不同打包方式下指向不同目录，能写就都写一份，Java 侧两个都找
    dirs = []
    for key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
        d = os.environ.get(key)
        if d and d not in dirs:
            dirs.append(d)
    for d in dirs:
        try:
            with open(os.path.join(d, "froglog_bar_color.txt"), "w") as f:
                f.write(hex_str)
        except Exception:
            pass


def _write_cmd_file(value: str) -> bool:
    """把一条命令写进应用私有目录；Java 侧每 400ms 检查一次（jnius 不可用时的兜底）。"""
    ok = False
    dirs = []
    for key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
        d = os.environ.get(key)
        if d and d not in dirs:
            dirs.append(d)
    for d in dirs:
        try:
            with open(os.path.join(d, "froglog_cmd.txt"), "w") as f:
                f.write(value)
            ok = True
        except Exception:
            pass
    return ok


def _android_edge_to_edge(bg_hex: str | None = None, nav_hex: str | None = None):
    """安卓：内容铺到系统栏后面，状态栏与手势条都透出页面底色。

    Qt 在窗口首次显示、切换主题（setStyleSheet）时都可能把系统栏重设，
    所以启动和每次换主题之后都要重放。bg_hex 是页面纯色底，用来给状态栏
    和 Activity 窗口底色兜底；nav_hex 是手势条颜色（默认与页面同色）。
    """
    _write_bar_color_file(bg_hex)
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
    except Exception:
        return

    def _argb(hex_str):
        c = QColor(hex_str) if hex_str else QColor()
        if not c.isValid():
            return 0                    # Color.TRANSPARENT
        v = (255 << 24) | (c.red() << 16) | (c.green() << 8) | c.blue()
        if v >= 1 << 31:
            v -= 1 << 32                # Java 的 int 是有符号的
        return v

    color = _argb(bg_hex)
    nav_color = _argb(nav_hex) if nav_hex else color

    @run_on_ui_thread
    def _apply():
        try:
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            if activity is None:
                return
            window = activity.getWindow()
            Build = autoclass("android.os.Build$VERSION")
            # 状态栏和手势条都必须露出来（时间/电量/手势条），不能被全屏标志藏掉
            window.clearFlags(1024)          # FLAG_FULLSCREEN
            window.setStatusBarColor(color)
            window.setNavigationBarColor(nav_color)
            if bg_hex:
                try:
                    ColorDrawable = autoclass("android.graphics.drawable.ColorDrawable")
                    window.setBackgroundDrawable(ColorDrawable(color))
                except Exception:
                    pass
            if Build.SDK_INT >= 29:
                window.setStatusBarContrastEnforced(False)
                window.setNavigationBarContrastEnforced(False)
            if Build.SDK_INT >= 30:
                window.setDecorFitsSystemWindows(False)
                ctrl = window.getInsetsController()
                if ctrl is not None:
                    # 底色深（主题 deep）→ 白色图标；浅底（复习页模板色）→ 深色图标
                    light_bg = theme.chrome_is_light(bg_hex)
                    appearance = (8 | 16) if light_bg else 0
                    ctrl.setSystemBarsAppearance(appearance, 8 | 16)
                    try:
                        # 确保时间、电量、手势条都显示（透明栏也不隐藏）
                        ctrl.show(autoclass("android.view.WindowInsets$Type").systemBars())
                    except Exception:
                        pass
            else:
                flags = 0x0100 | 0x0200 | 0x0400
                if theme.chrome_is_light(bg_hex):
                    flags |= 0x0010 | 0x2000
                window.getDecorView().setSystemUiVisibility(flags)
            try:
                bars = autoclass("org.kivy.android.FrogLogSystemBars")
                bars.barColor = color
                bars.navBarColor = nav_color
                # 直接让 Java 立刻重铺一次：不依赖颜色文件是否读到（这条最优先）
                bars.setColor(color, activity)
            except Exception:
                pass
        except Exception:
            pass

    try:
        _apply()
    except Exception:
        pass


def _android_edge_to_edge_safe(bg_hex: str | None = None, nav_hex: str | None = None):
    try:
        _android_edge_to_edge(bg_hex, nav_hex)
    except Exception:
        pass


def resolve_family() -> str:
    """挑一个系统里真实存在的字体（offscreen 截图时也能出字）。

    QFontDatabase.families() 在 Windows 上要枚举全部字体（几百毫秒），
    以前每次切主题都调一遍，导致主题切换要卡 0.6~0.8 秒。这里缓存一次。
    """
    global _FAMILY_CACHE
    if _FAMILY_CACHE:
        return _FAMILY_CACHE
    fams = set(QFontDatabase.families())
    for name in ("Microsoft YaHei UI", "Microsoft YaHei", "Alibaba PuHuiTi 2.0",
                 "SimHei", "PingFang SC", "Noto Sans CJK SC"):
        if name in fams:
            _FAMILY_CACHE = name
            return name
    _FAMILY_CACHE = "Sans Serif"
    return _FAMILY_CACHE


MAIN_TABS = [("today", "今日"), ("library", "记忆"), ("plan", "征途"),
             ("insights", "战果")]
NO_NAV = {"review", "settings", "appearance", "memo", "split", "templates", "deck", "groups", "sync", "archive", "cards", "card_edit", "sched", "stats", "backup", "frog_records", "medals", "trash", "monsters", "search"}


class BgLayer(QWidget):
    """整页渐变底：7 套 Anki 主题的径向/线性底色都画在这里。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._override: str | None = None   # 复习页临时覆盖成卡片模板底色

    def set_override(self, hex_color: str | None):
        self._override = hex_color
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        if self._override:
            p.fillRect(self.rect(), QColor(self._override))
            return
        win = self.window()
        tid = getattr(win, "theme_id", None)
        # 整页奶白：系统栏区域也透出奶白，与参考图一致；不再单独刷深色条。
        theme.paint_page_bg(p, self.rect(), tid)
        # 手帐纸面点阵：用当前主题的浅线色，密度和纸张一致
        t = theme.theme_tokens(tid or theme.DEFAULT_THEME)
        p.setPen(QPen(QColor(t["line"]), 1))
        step = 20
        for y in range(step, self.height(), step):
            for x in range(step, self.width(), step):
                p.drawPoint(x, y)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = Store()
        self.session = None
        self._review_page = None
        self.deck_scroll: dict = {}      # 卡包浏览列表的滚动位置（按 卡包/档位/卡组 记）
        self.deck_selection = {}
        self.search_recent: list[str] = []   # 搜索页最近关键词（进程内缓存，同时写入 settings）
        self.search_kind = "card"            # 搜索页当前标签：卡包 / 卡组 / 卡片
        self.library_domain = None
        self.lan_server = None
        self._history: list[tuple[str, dict]] = []
        self._undo: list[dict] = []
        self._nav_back = False
        self._exit_press_at = 0.0   # 主页面第一次返回后的时间；2 秒内第二次返回直接退出
        # 征途任务：只在「学习页（review）」跑表；切页面/失焦/最小化/关窗都会暂停
        self.quest_timer = QTimer(self)
        self.quest_timer.setInterval(1000)
        self.quest_timer.timeout.connect(self._quest_tick)
        self.setWindowTitle(brand.NAME)
        # Qt 6.9+：内容铺到状态栏和手势条后面，渐变背景才能覆盖整块屏幕。
        # 没这个提示时 Qt 会把窗口退回安全区内，系统栏区域会露出主题白底。
        if hasattr(Qt, "ExpandedClientAreaHint"):
            self.setWindowFlag(Qt.ExpandedClientAreaHint, True)
        if _IS_ANDROID:
            # 安卓必须让窗口铺满整块屏幕。固定 resize()/maximumWidth() 会让窗口
            # 比屏幕小一圈，右侧和底部就会露出 Activity 的白底。
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            scr = QApplication.primaryScreen()
            if scr is not None:
                self.resize(scr.size())
        else:
            self.setMinimumSize(380, 700)
            self.resize(430, 880)
            self.setMaximumWidth(560)
        # 窗口底色 = 安全区那一条（安卓窗口内容从状态栏下方开始，这条由窗口底填）：
        # 必须是主题深色，和顶部色带 / 底部 dock 连成一片；写死纸色就会露「奶白条」。
        _tid = self.store.settings.get("theme") or theme.DEFAULT_THEME
        self.setStyleSheet(f"QMainWindow{{background:{theme.chrome_bg_color(_tid).name()};}}")
        # 安卓系统返回键会作为 Qt.Key_Back 送到应用里，这里全局接住
        QApplication.instance().installEventFilter(self)

        root = QWidget()
        root.setObjectName("root")
        self.root = root
        self.setCentralWidget(root)
        # QMainWindow 的内部布局默认会把窗口最小宽度写成内容最小宽度
        # （底部 4 个导航按钮约 364px），窄屏 360dp 时窗口被顶宽，右侧就被裁掉。
        # 关闭这个约束，并显式给窗口一个可收缩的最小宽度。
        win_lay = self.layout()
        if win_lay is not None:
            win_lay.setSizeConstraint(QLayout.SetNoConstraint)
        if _IS_ANDROID:
            self.setMinimumSize(0, 0)
        else:
            self.setMinimumSize(380, 700)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.setSizeConstraint(QLayout.SetNoConstraint)
        root.setMinimumWidth(0)
        self.root_layout = outer

        self.column = QWidget()
        self.column.setObjectName("phoneColumn")
        self.column.setMinimumWidth(0)
        col = QVBoxLayout(self.column)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.setSizeConstraint(QLayout.SetNoConstraint)

        self.stack = QStackedWidget()
        self.stack.setMinimumWidth(0)
        col.addWidget(self.stack, 1)

        self.nav = QFrame()
        self.nav.setFixedHeight(65)
        self.nav.setMinimumWidth(0)
        self.nav.setObjectName("navFrame")
        nav_outer = QHBoxLayout(self.nav)
        nav_outer.setContentsMargins(0, 0, 0, 0)
        nav_outer.setSpacing(0)
        nav_outer.setSizeConstraint(QLayout.SetNoConstraint)
        self.nav_bar = W.NavDock()
        self.nav_bar.setMinimumWidth(0)
        self.nav_bar.setObjectName("navBar")
        self.nav_bar.setStyleSheet("QFrame#navBar{background:transparent;border:none;}")
        nav_lay = QHBoxLayout(self.nav_bar)
        nav_lay.setContentsMargins(4, 0, 4, 0)
        nav_lay.setSpacing(4)
        nav_lay.setAlignment(Qt.AlignBottom)
        nav_lay.setSizeConstraint(QLayout.SetNoConstraint)
        nav_outer.addWidget(self.nav_bar)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = {}
        for key, name in MAIN_TABS:
            b = W.NavButton(key, name)
            self.nav_group.addButton(b)
            b.clicked.connect(lambda _, k=key: self.show_page(k))
            nav_lay.addWidget(b, 1)
            self.nav_buttons[key] = b
        col.addWidget(self.nav)

        outer.addWidget(self.column, 1)

        self.toast_label = QLabel("", root)
        self.toast_label.hide()
        self.toast_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.toast_label.setAlignment(Qt.AlignCenter)
        toast_shadow = QGraphicsDropShadowEffect(self.toast_label)
        toast_shadow.setBlurRadius(16)
        toast_shadow.setOffset(0, 0)
        toast_shadow.setColor(QColor(0, 0, 0, 32))
        self.toast_label.setGraphicsEffect(toast_shadow)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast_label.hide)

        # 渐变底：放在 root 最底层，column / 页面 / 底栏都透明，渐变能透出来
        self.bg = BgLayer(root)
        self.bg.setGeometry(root.rect())
        self.bg.lower()

        self._chrome_override: str | None = None   # 复习页临时把系统栏换成卡片模板底色
        self.apply_theme()
        self.show_page("today")
        self.quest_timer.start()
        self._flush_timer = QTimer(self)      # 空闲落盘：最多 0.7s 写一次
        self._flush_timer.timeout.connect(self.store.flush)
        self._flush_timer.start(700)
        QTimer.singleShot(400, self.maybe_settle)
        # 空闲时预热一张复习页：第一次进学习页不用现场加载字体/样式/文本排版
        QTimer.singleShot(800, self._prewarm_review)   # 启动后尽快预热，第一次点卡组就是热的

    def _prewarm_review(self):
        """在后台把复习页的字体、样式、文本排版缓存热一遍（用完即删，不显示）。"""
        try:
            cards = self.store.live_cards()
            if not cards:
                return
            card = cards[0]
            old = self.session
            self.session = {
                "queue": [card], "index": 0, "revealed": False,
                "picked": None, "submitted": False, "ratings": [],
                "started": now_ms(), "card_start": now_ms(),
                "practice": True, "deck_id": card.get("deck_id"),
            }
            if self._review_page is None:
                self._review_page = ReviewPage(self)
            page = self._review_page
            page.resize(430, 880)
            page.render()
            page.grab()                 # 逼出一次真正的排版 + 绘制
            page.setParent(None)        # 先挂空，等真正进复习页再放进栈里
        except Exception:
            pass
        finally:
            try:
                self.session = old
            except Exception:
                self.session = None

    # ------------------------------------------------------------ 主题
    def apply_theme(self):
        tid = self.store.settings.get("theme")
        if not tid:
            tid = theme.DEFAULT_THEME
        self.theme_id = tid if tid in theme.THEMES else theme.DEFAULT_THEME
        t = theme.theme_tokens(self.theme_id)
        theme.set_font(resolve_family())
        W.set_tokens(t)
        self._style_toast()
        app = QApplication.instance()
        app.setFont(QFont(theme.FONT, 11))
        app.setStyleSheet(theme.build_qss(t))
        # 窗口自身底色 = 状态栏安全区那一条：必须是主题深色（和顶栏色带同色），
        # 之前写页面浅色底/纸色，深色顶栏上方就会露出一条浅色带（「奶白条」）。
        # 这行是控件级样式，优先级高于全局 QSS 的 QMainWindow 规则。
        page_bg = theme.page_bg_color(self.theme_id).name()
        chrome = theme.chrome_bg_color(self.theme_id).name()
        self.setStyleSheet(f"QMainWindow{{background:{chrome};}}")
        # QPA 在安卓上还会用窗口 palette 的 Window 色填安全区，两处保持一致
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(chrome))
        self.setPalette(pal)
        if hasattr(self, "bg"):
            self.bg.update()
        # 底部 dock 铺主题深色：和顶部色带呼应，形成手帐封皮感
        self.nav.setStyleSheet(
            "QFrame#navFrame{background:transparent;border:none;}"
        )
        self.nav_bar.setStyleSheet("QFrame#navBar{background:transparent;border:none;}")
        for b in self.nav_buttons.values():
            b.update()
        if hasattr(self, "bg"):
            self.bg.update()
        self._apply_android_bars()
        # 换主题时若正处在复习页（系统栏被临时覆盖成模板色），要把覆盖色重新套回去，
        # 否则 _apply_android_bars 会把它冲回主题 page_bg，上下又出现色差。
        if getattr(self, "_chrome_override", None):
            self.set_chrome_bg(self._chrome_override)

    def _apply_android_bars(self):
        """状态栏 / 手势条铺主题深色 + 白色系统图标（换主题后 Qt 可能重置）。"""
        if not _IS_ANDROID:
            return
        # 安全区那一条由 Activity 窗口背景填：必须和顶部色带、底部 dock 同色（deep），
        # 用页面浅色底就会在深色顶栏上方露出一条浅色带 —— 就是反复出现的「奶白条」。
        chrome = self._chrome_override or theme.chrome_bg_color(self.theme_id).name()
        page_bg = theme.page_bg_color(self.theme_id).name()
        write_log = getattr(sys, "froglog_log", None)
        if callable(write_log):
            try:
                scr = self.screen().geometry() if self.screen() else None
                write_log(f"系统栏底色 chrome={chrome} page={page_bg} "
                          f"override={getattr(self, '_chrome_override', None)} "
                          f"窗口={self.width()}x{self.height()} "
                          f"屏幕={scr.width() if scr else 0}x{scr.height() if scr else 0} "
                          f"insets={getattr(self, '_sys_top', 0)}/{getattr(self, '_sys_bottom', 0)}")
            except Exception:
                pass
        for ms in (0, 300, 1200, 3000):
            QTimer.singleShot(ms, lambda c=chrome: _android_edge_to_edge_safe(c, c))

    def set_chrome_bg(self, hex_color: str | None):
        """复习页：把系统栏临时换成卡片模板色；传 None 恢复主题深色。

        三层必须一起改，否则安卓上某一层优先级更高会盖回来——就是「奶白条」老问题：
          1) BgLayer 自绘（Qt 窗口若铺满，安全区由它兜底）
          2) 控件级 QMainWindow 样式表（优先级高于全局表）
          3) Java 侧 Activity 窗口底（读 froglog_bar_color.txt，安卓 15+ 的实际决定层）
        """
        if hex_color is None:
            chrome = theme.chrome_bg_color(self.theme_id).name()
            target = chrome
            self._chrome_override = None
            self.bg.set_override(None)
        else:
            chrome = target = hex_color
            if getattr(self, "_chrome_override", None) == target:
                return
            self._chrome_override = target
            self.bg.set_override(target)
        # 窗口底（安全区那条）跟着一起换，否则 Activity/窗口底会把深色顶栏盖出一条浅带
        self.setStyleSheet(f"QMainWindow{{background:{target};}}")
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(target))
        self.setPalette(pal)
        if _IS_ANDROID:
            for ms in (0, 300):
                QTimer.singleShot(ms, lambda c=chrome: _android_edge_to_edge_safe(c, c))

    def _sync_bg(self):
        # 背景层铺满整个 central widget。安卓上窗口已被拉到全屏，
        # root.rect() 就是整块屏幕（含状态栏/手势条区域）。
        if hasattr(self, "bg") and hasattr(self, "root"):
            self.bg.setGeometry(self.root.rect())
            self.bg.lower()

    @staticmethod
    def chrome_bottom_padding() -> int:
        """普通页 dock 与学习页共用的固定手势区间距。

        安卓冷启动时 safeAreaMargins 常先报 0，点击手势条后才报真实值；若直接
        拿它布局，底栏必然在两种高度之间跳。这里固定采用点击后规则的上限 26。
        """
        return _ANDROID_BOTTOM_PAD if _IS_ANDROID else 0

    def _sync_system_insets(self):
        """内容避开状态栏/手势条，背景层仍铺满整块屏幕。"""
        wh = self.windowHandle()
        top = bottom = 0
        if wh is not None:
            if getattr(self, "_insets_window", None) is not wh:
                self._insets_window = wh
                if hasattr(wh, "safeAreaMarginsChanged"):
                    wh.safeAreaMarginsChanged.connect(
                        lambda *_: self._sync_system_insets())
            if hasattr(wh, "safeAreaMargins"):
                margins = wh.safeAreaMargins()
                top = max(0, margins.top())
                bottom = max(0, margins.bottom())
        self._sys_top = top
        self._sys_bottom = bottom
        # dock 铺满到屏幕最底：不再给系统手势条留额外色带（用户要求去掉那条间距）。
        if hasattr(self, "nav"):
            self.nav.setFixedHeight(65)
            outer = self.nav.layout()
            if outer is not None:
                outer.setContentsMargins(0, 0, 0, 0)
        # 顶部不再留任何空白：安卓窗口内容本来就从状态栏下方开始，
        # 再叠一次 safeArea 就会多出一条空带。页面顶栏贴住内容区顶部即可。
        if hasattr(self, "root_layout"):
            self.root_layout.setContentsMargins(0, 0, 0, 0)
        if hasattr(self, "bg"):
            self.bg.update()
        if top + bottom > 0 and not getattr(self, "_insets_logged", False):
            self._insets_logged = True
            write_log = getattr(sys, "froglog_log", None)
            if callable(write_log):
                try:
                    scr = self.screen().geometry()
                    write_log(f"系统栏适配: 窗口 {self.width()}x{self.height()} "
                              f"屏幕 {scr.width()}x{scr.height()} "
                              f"insets={top}/{bottom} "
                              f"flags=0x{int(self.windowFlags()):x}")
                except Exception:
                    pass

    def _drop_review_cache(self):
        """换主题后让常驻的复习页重建，顶栏/底栏用新主题色。"""
        if getattr(self, "_review_page", None) is not None:
            try:
                self._review_page.deleteLater()
            except Exception:
                pass
            self._review_page = None

    def _clear_page_cache(self):
        """主题变了：缓存页里都是旧配色，直接丢掉，下次进来重建。"""
        cache = getattr(self, "_page_cache", None)
        if not cache:
            return
        cur = self.stack.currentWidget()
        for page in list(cache.values()):
            if page is cur:
                continue
            self.stack.removeWidget(page)
            page.deleteLater()
        cache.clear()

    def set_theme(self, tid: str):
        self.store.settings["theme"] = tid
        self.store.settings["dark"] = theme.theme_is_dark(tid)
        self.store.save()
        self.apply_theme()
        self._drop_review_cache()
        self._clear_page_cache()
        cur = self.stack.currentWidget()
        if cur and hasattr(cur, "build"):
            cur.build()

    def set_dark(self, dark: bool):
        self.store.settings["dark"] = bool(dark)
        self.store.save()
        self.apply_theme()
        self._drop_review_cache()
        self._clear_page_cache()
        cur = self.stack.currentWidget()
        if cur and hasattr(cur, "build"):
            cur.build()

    # ------------------------------------------------------------ 导航
    def showEvent(self, e):
        super().showEvent(e)
        self._sync_bg()
        self._sync_system_insets()
        QTimer.singleShot(0, self._sync_bg)
        QTimer.singleShot(0, self._sync_system_insets)
        QTimer.singleShot(120, self._sync_system_insets)
        if _IS_ANDROID:
            self._fit_screen()
            QTimer.singleShot(200, self._fit_screen)
            QTimer.singleShot(800, self._fit_screen)
            self._apply_android_bars()
            QTimer.singleShot(6000, self._apply_android_bars)
        if not getattr(self, "_centered", False):
            self._centered = True
            if not _IS_ANDROID:
                W.center_on_screen(self)

    def _fit_screen(self):
        """安卓：把窗口拉到整块屏幕，避免右侧/底部露出白边。"""
        try:
            scr = self.screen()
            if scr is not None:
                g = scr.geometry()
                if self.geometry() != g:
                    self.setGeometry(g)
        except Exception:
            pass
        self._sync_bg()
        self._sync_system_insets()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        # 窗口尺寸（含系统栏适配后的全屏尺寸）变化时重新铺满渐变，避免上下露出底色。
        self._sync_bg()

    def show_page(self, key: str, **kw):
        self._exit_press_at = 0.0   # 任何主动切页都取消“第二次返回退出”的待命状态
        # 连点底栏同一个 tab 时不再重建页面：重建会让整页闪一下、连点就越点越卡。
        prev_spec = getattr(self, "_cur_spec", None)
        if (prev_spec is not None and key in self.nav_buttons
                and prev_spec[0] == key and prev_spec[1] == dict(kw)):
            self.nav_buttons[key].setChecked(True)
            self.nav.setVisible(key not in NO_NAV)
            return
        prev = prev_spec
        # 卡片编辑页会把全局 token 换成卡片模板配色；离开时恢复主题 token。
        W.set_tokens(theme.theme_tokens(self.theme_id))
        # 计时只认学习页：离开就自动暂停，进来就接着跑（开关只负责武装任务）
        if prev is not None and prev[0] in ("review", "card_edit") and key != prev[0]:
            if prev[0] == "review":
                self.store.quest_pause_clock()
            self.set_chrome_bg(None)   # 退出这些页面：系统栏恢复主题深色
        if key == "review":
            self.store.quest_start_clock()
        if prev is not None and not self._nav_back and prev != (key, dict(kw)):
            self._history.append(prev)
            if len(self._history) > 40:
                self._history.pop(0)
        self._cur_prev = prev
        self._cur_spec = (key, dict(kw))
        self.store.flush()
        old = self.stack.currentWidget()
        if key == "review":
            # 学习页常驻：切走时不销毁，下次进来直接换 current（省掉整页重建）
            page = self._review_page
            if page is None:
                from pages.review import ReviewPage as _RP
                page = self._review_page = _RP(self)
            if self.stack.indexOf(page) < 0:
                self.stack.addWidget(page)
            self.stack.setCurrentWidget(page)
        else:
            # 底部主 tab 页面缓存：来回切换不再重建整页（构建 + 首次排版最耗时）
            cache = getattr(self, "_page_cache", None)
            if cache is None:
                cache = self._page_cache = {}
            page = cache.get(key) if key in self.nav_buttons else None
            fresh = page is None
            if fresh:
                page = self._make(key, **kw)
                if page is None:
                    return
                if key in self.nav_buttons:
                    cache[key] = page
                    # 只留最近 3 个页面：手机上同时挂太多整页控件会拖慢滚动
                    while len(cache) > 3:
                        victim = next((k for k in cache if cache[k] is not page), None)
                        if victim is None:
                            break
                        old_page = cache.pop(victim)
                        if old_page is not self.stack.currentWidget():
                            self.stack.removeWidget(old_page)
                            old_page.deleteLater()
            if self.stack.indexOf(page) < 0:
                self.stack.addWidget(page)
            self.stack.setCurrentWidget(page)
            if old is not None and old is not page and old is not self._review_page:
                if old in cache.values():
                    pass                      # 缓存页保留，不能销毁
                else:
                    self.stack.removeWidget(old)
                    old.deleteLater()
        if hasattr(page, "on_show"):
            page.on_show()
        # 安卓没有滚轮：页面里的 QScrollArea 必须装 QScroller 才能手指拖动
        # （带 QTextEdit 的编辑页除外：手势会抢走长按/拖选，见 TOUCH_SCROLL）
        if getattr(page, "TOUCH_SCROLL", True):
            W.enable_touch_scroll_deep(page)
        self.nav.setVisible(key not in NO_NAV)
        if key in self.nav_buttons:
            self.nav_buttons[key].setChecked(True)

    # ---------- 征途：领取任务 / 学习页跑表 ----------
    def claim_quest(self, mins: int = 25):
        self.store.quest_claim(mins)
        self.toast(f"已领取 {mins} 分钟任务 · 去学习页开始计时")

    def abandon_quest(self):
        self.store.quest_reset()
        self.toast("已放弃本次任务")
        self._refresh_quest_ui(True)

    def _quest_tick(self):
        """每秒：够了就结算、跨过 0 点就把昨天的任务清零，然后刷新计时显示。"""
        # 跨天：正在学习时先不打断，等离开学习页再清零
        if (day_str() != (self.store.game.get("last_day") or "")
                and not self.store.quest_running()):
            self.maybe_settle()
            self._refresh_quest_ui(True)
            return
        if self.store.quest.get("status") == "active":
            done = self.store.quest_complete()
            if done:
                r = done.get("reward") or {}
                self.toast(f"征途完成 · 经验 +{r.get('xp', 0)} · 金币 +{r.get('gold', 0)}")
                self._refresh_quest_ui(True)
                return
        self._refresh_quest_ui()

    def _refresh_quest_ui(self, full: bool = False):
        cur = self.stack.currentWidget()
        fn = getattr(cur, "refresh_quest", None) if cur is not None else None
        if fn is None:
            return
        try:
            fn(full)
        except TypeError:
            fn()

    # ---------- 征途：数值反馈 / 升级 / 跨天结算 ----------
    def game_feedback(self, res: dict):
        """一次得分后的 Toast 与升级弹层。"""
        parts = []
        if res.get("xp"):
            parts.append(f"+{res['xp']} 经验")
        if res.get("gold"):
            parts.append(f"+{res['gold']} 金币")
        if res.get("hp"):
            parts.append(f"{res['hp']} 生命")
        if res.get("streak"):
            parts.append(f"连击 {res['streak']}")
        if parts:
            self.toast(" · ".join(parts))
        for ev in res.get("events") or []:
            if ev.get("type") == "levelup":
                lv = int(ev.get("lv") or 1)
                QTimer.singleShot(0, lambda v=lv: self.show_levelup(v))

    def show_levelup(self, lv: int):
        from pages.journey_dialogs import LevelUpDialog
        pts = int(self.store.game.get("attr_points") or 0)
        dlg = LevelUpDialog(lv, pts, self)
        dlg.exec()
        if dlg.picked:
            self.store.allocate_point(dlg.picked)
            self.toast("属性点已分配")
        self._refresh_quest_ui(True)

    def maybe_settle(self):
        """跨天时弹一次结算摘要（幂等：同一天只会有摘要一次）。"""
        info = self.store.run_daily_cron()
        if not info:
            return
        # 昨天什么都没干就别弹窗了（回血/清零已经由 run_daily_cron 做掉）
        if not info.get("records") and not info.get("missed"):
            return
        from pages.journey_dialogs import SettleDialog
        SettleDialog(info, self).exec()
        self._refresh_quest_ui(True)

    def _make(self, key, **kw):
        if key == "today":
            return TodayPage(self)
        if key == "library":
            return LibraryPage(self, kw.get("domain"), kw.get("round_id"))
        if key == "search":
            return SearchPage(self, kw.get("query", ""))
        if key == "monsters":
            from pages.monsters import MonstersPage
            page = MonstersPage(self)
            self.stack.addWidget(page)
            self.stack.setCurrentWidget(page)
            return page
        if key == "trash":
            from pages.trash import TrashPage
            return TrashPage(self)
        if key == "stats":
            return StatsPage(self)
        if key == "sched":
            return SchedPage(self, kw.get("deck_id"))
        if key == "card_edit":
            return CardEditPage(self, kw.get("card_id"),
                                kw.get("deck_id"), kw.get("group"))
        if key == "cards":
            return CardsPage(self, kw.get("kind", "due"))
        if key == "archive":
            return ArchivePage(self, kw.get("domain_id"))
        if key == "sync":
            return SyncPage(self)
        if key == "groups":
            return AllGroupsPage(self)
        if key == "plan":
            return PlanPage(self)
        if key == "insights":
            return InsightsPage(self)
        if key == "settings":
            return SettingsPage(self)
        if key == "appearance":
            return AppearancePage(self)
        if key == "backup":
            return BackupPage(self)
        if key == "deck":
            return DeckPage(self, kw.get("deck_id", ""))
        if key == "medals":
            from pages.medals import MedalsPage
            return MedalsPage(self)
        if key == "frog_records":
            from pages.frog_records import FrogRecordsPage
            return FrogRecordsPage(self)
        if key == "review":
            return ReviewPage(self)
        if key == "memo":
            return MemoPage(self)
        if key == "split":
            return SplitPage(self)
        if key == "templates":
            return TemplatesPage(self, kw.get("deck_id"))
        self.toast(f"未知页面：{key}")
        return None

    # ------------------------------------------------------------ 复习
    def start_review(self, deck_id=None, single=None, group=None, practice=False):
        s = self.store
        if single:
            card = s.card(single)
            queue = [card] if card else []
        elif practice:
            queue = s.practice_cards(deck_id)
        else:
            # 卡组必须参与限额计算：先按整卡包取前 N 张再按卡组过滤，
            # 会把「今天的新卡额度」先花在别的卡组上，这个组就一张不剩了。
            queue = s.study_queue(deck_id, group=group)
        if group and (practice or single):
            queue = [c for c in queue if c.get("group") == group]
        if not queue:
            # 区分「真没有到期的卡」和「今天的新卡/复习额度用完了」
            due = s.due_cards(deck_id)
            if group:
                due = [c for c in due if c.get("group") == group]
            self.toast("今天的额度用完了，明天再来" if due else "没有可复习的卡片")
            return
        self.review_back = getattr(self, "_cur_spec", None)
        self.session = {
            "queue": queue, "index": 0, "revealed": False,
            "picked": None, "submitted": False, "ratings": [],
            "started": now_ms(), "card_start": now_ms(),
            "practice": bool(practice) or bool(single),
            "deck_id": deck_id,
        }
        self.show_page("review")

    def start_review_cards(self, cards, title: str = "回顾"):
        """用一组指定卡片开一次复习（每日回顾用）。"""
        cards = [c for c in cards if not c.get("archived")]
        if not cards:
            self.toast("没有可复习的卡片")
            return
        self.review_back = getattr(self, "_cur_spec", None)
        self.session = {
            "queue": list(cards), "index": 0, "revealed": False,
            "picked": None, "submitted": False, "ratings": [],
            "started": now_ms(), "card_start": now_ms(),
            "practice": False, "deck_id": None, "title": title,
        }
        self.show_page("review")

    UNDO_FIELDS = ("due", "interval", "reps", "ease", "lapses", "last_review",
                   "state", "step", "stability", "difficulty")

    def _snapshot(self, card: dict) -> dict:
        return {"id": card["id"],
                "fields": {k: card.get(k) for k in self.UNDO_FIELDS},
                "reviews": len(self.store.reviews)}

    def undo(self) -> bool:
        """撤销上一次评分（Anki 的 Undo）。"""
        if not self._undo:
            self.toast("没有可撤销的操作")
            return False
        snap = self._undo.pop()
        card = self.store.card(snap["id"])
        if not card:
            return False
        for k, v in snap["fields"].items():
            if v is None:
                card.pop(k, None)
            else:
                card[k] = v
        del self.store.reviews[snap["reviews"]:]
        self.store.save()
        if self.session:
            self.session["index"] = max(0, self.session["index"] - 1)
            # 上一次评分如果把这卡放回了学习队列，撤销时要把那一条也去掉
            ids = self.session.get("requeued") or []
            if ids:
                cid = ids.pop()
                q = self.session["queue"]
                for k in range(len(q) - 1, self.session["index"], -1):
                    if q[k].get("id") == cid:
                        q.pop(k)
                        break
            if self.session["ratings"]:
                self.session["ratings"].pop()
            self.session["revealed"] = False
            self.session["picked"] = None
            self.session["submitted"] = False
            cur = self.stack.currentWidget()
            if hasattr(cur, "render"):
                cur.render()
        self.toast("已撤销")
        return True

    def _requeue_learning(self, ses: dict, card: dict, due: int):
        """把刚进学习/重学步骤的卡按到期时间放回队尾（20 分钟内才算）。"""
        if due > now_ms() + 20 * 60 * 1000:
            return
        q = ses["queue"]
        pos = ses["index"] + 1
        while pos < len(q) and int(q[pos].get("due") or 0) <= due:
            pos += 1
        q.insert(pos, card)
        ses.setdefault("requeued", []).append(card["id"])

    def rate_card(self, rating: int):
        ses = self.session
        if not ses:
            return
        if ses["index"] >= len(ses["queue"]):
            return
        card = ses["queue"][ses["index"]]
        prev_iv = card["interval"]
        if not ses["practice"]:
            pre_state = card.get("state") or ("review" if int(card.get("reps") or 0) else "new")
            self._undo.append(self._snapshot(card))
            if len(self._undo) > 50:
                self._undo.pop(0)
            cfg = self.store.sched_cfg(card.get("deck_id"),
                                       note_id=card.get("note_id"),
                                       card_id=card.get("id"))
            res = FS.step(card, rating, now_ms(), cfg=cfg)
            card.update(
                interval=res["interval"], reps=res["reps"], ease=card.get("ease", 2.5),
                lapses=res["lapses"], due=res["due"], last_review=now_ms(),
                state=res["state"], step=res["step"],
                stability=res["stability"], difficulty=res["difficulty"],
            )
            self.store.add_review(card, rating, prev_iv, res["interval"],
                                  now_ms() - ses["card_start"])
            if res.get("leech") and rating == 0:
                tags = set(card.get("tags") or [])
                if "leech" not in tags:
                    card["tags"] = list(tags) + ["leech"]
                    self.toast("这张卡累计遗忘 8 次，已标记 leech")
            # 每日计数：按「作答前」的状态记（Anki 的 new_today / review_today）
            self.store.bump_deck_stats(card.get("deck_id"),
                                       was_new=(pre_state == "new"),
                                       was_review=(pre_state == "review"),
                                       persist=False)
            # Anki 的行为：点了「重来」进学习/重学步骤后，到点要再出现一次（同一会话内）
            if res["state"] in ("learning", "relearning"):
                self._requeue_learning(ses, card, int(res["due"]))
            self.store.save_deferred()  # 先记脏，空闲时统一落盘
        ses["ratings"].append(rating)
        ses["index"] += 1
        ses["revealed"] = False
        ses["submitted"] = False
        ses["picked"] = None
        ses["card_start"] = now_ms()
        cur = self.stack.currentWidget()
        if isinstance(cur, ReviewPage):
            cur.render()

    def sync_now(self, mode: str = "auto") -> str:
        """按 Anki 的方式同步：自动判方向，冲突时让用户选上传还是下载。

        网络请求放到后台线程，避免点一下「同步」整个窗口卡住（超时可达 20 秒）。
        """
        if getattr(self, "_sync_job", None) and self._sync_job.is_alive():
            return ""
        import sync as S
        from pages.sync import sync_cfg
        if mode == "auto":
            self._sync_cfg = dict(sync_cfg(self.store))
        cfg = getattr(self, "_sync_cfg", None) or dict(sync_cfg(self.store))
        store = self.store
        self._sync_result = None

        def work():
            try:
                self._sync_result = ("ok", S.do_sync(store, cfg, mode), None)
            except Exception as e:
                self._sync_result = ("err", str(e), e)

        self._sync_job = threading.Thread(target=work, daemon=True)
        self._sync_job.start()
        QTimer.singleShot(150, self._poll_sync)
        return ""

    def _poll_sync(self):
        if self._sync_job and self._sync_job.is_alive():
            QTimer.singleShot(150, self._poll_sync)
            return
        kind, msg, exc = self._sync_result or ("err", "未知错误", None)
        import sync as S
        if kind == "ok":
            self.toast(msg)
            cur = self.stack.currentWidget()
            if cur and hasattr(cur, "build"):
                cur.build()
            return
        if isinstance(exc, S.SyncConflict):
            choice = self._ask_sync_conflict(exc)
            if not choice:
                self.toast("已取消同步")
                return
            self.sync_now(choice)
            return
        self.toast(f"同步失败：{msg}")

    def _ask_sync_conflict(self, e) -> str | None:
        from pages.sync import SyncConflictDialog
        dlg = SyncConflictDialog(e.local_at, e.remote_at,
                                 getattr(e, 'local_cards', 0),
                                 getattr(e, 'remote_cards', 0), self)
        dlg.exec()
        return dlg.choice

    def go_back(self):
        """返回上一个操作的页面（统一入口）。"""
        while self._history:
            key, kw = self._history.pop()
            cur = getattr(self, "_cur_spec", None)
            if key == "review" and cur and cur[0] == "review":
                continue        # 从复习页退出时，跳过复习页本身
            self._nav_back = True
            try:
                self.show_page(key, **kw)
            finally:
                self._nav_back = False
            return
        self.show_page("today")

    # ------------------------------------------------- 系统返回键（安卓）
    def _android_home(self) -> bool:
        """安卓：把任务切到后台（回桌面），界面原样保留，再次打开还在这一页。"""
        if not _IS_ANDROID:
            return False
        # 首选 jnius 直接调用注入的 Java 方法（内部会切到主线程）
        try:
            from jnius import autoclass
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            if activity is not None:
                autoclass("org.kivy.android.FrogLogSystemBars").goHome(activity)
                return True
        except Exception:
            pass
        # jnius 不可用：写命令文件，由 Java 轮询执行
        return _write_cmd_file("home")

    def _leave_app(self):
        """离开 App：安卓退到桌面并保留后台界面，绝不 quit（否则 p4a 会弹错误框）。"""
        self.store.quest_pause_clock()
        self.store.flush()
        if _IS_ANDROID:
            self._android_home()
            return
        QApplication.instance().quit()

    def handle_back(self) -> bool:
        """返回键：子页面正常回退；今日/记忆/征途/战果两次返回回桌面。"""
        cur = getattr(self, "_cur_spec", None)
        if cur is not None and cur[0] == "review":
            self.exit_review()
            return True
        # 只有四个主页面本身才算「最外层」；library 文件夹（带 round_id）等子页面
        # 复用同一个 key，必须继续走历史返回，不能被两次返回逻辑吞掉。
        if cur is not None and cur[0] in self.nav_buttons and not cur[1]:
            now = time.monotonic()
            if now - self._exit_press_at <= 2.0:
                self._exit_press_at = 0.0
                self._leave_app()
                return True
            self._exit_press_at = now
            self.toast("再按一次退出")
            return True
        if self._history:
            self.go_back()
            return True
        return False

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.ApplicationActivate:
            # 从后台回来重新计时，避免回到前台后一次返回就被当成第二次。
            self._exit_press_at = 0.0
        if ev.type() == QEvent.KeyPress and ev.key() == Qt.Key_Back:
            modal = QApplication.activeModalWidget()
            if isinstance(modal, QDialog):
                modal.reject()          # 有弹窗时，返回键先关弹窗
                return True
            if modal is not None:
                return False
            return self.handle_back()
        return super().eventFilter(obj, ev)

    def exit_review(self):
        self.session = None
        page = getattr(self, "_review_page", None)
        if page is not None:
            page._resize_timer.stop()      # 别让延迟重绘在退出后再触发
            page._waiting = False
        self.go_back()

    # ------------------------------------------------------------ Toast
    def _style_toast(self):
        """提示卡片：纯白底 + 四周均匀的轻阴影，不用黑底白字。"""
        t = W.T
        self.toast_label.setStyleSheet(
            "background:#FFFFFF;color:%s;border:none;border-radius:16px;"
            "padding:12px 24px;font-size:15px;font-weight:600;" % t["ink"])

    def _place_toast(self):
        """提示固定在 App 页面正中间。"""
        lb = self.toast_label
        lb.adjustSize()
        host = self.root
        lb.move(max(0, (host.width() - lb.width()) // 2),
                max(0, (host.height() - lb.height()) // 2))

    def toast(self, text: str):
        self.toast_label.setText(text)
        self._place_toast()
        self.toast_label.raise_()
        self.toast_label.show()
        self._toast_timer.start(1800)

    # ------------------------------------------------- 只认「学习页」的计时
    # 注意：只按「页面 / 最小化 / 关窗」暂停，不按窗口失焦暂停。
    # 失焦是很常见的（截图、切去看资料），一失焦就把倒计时冻住反而像坏了。
    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() != QEvent.WindowStateChange:
            return
        if self.isMinimized():
            self.store.quest_pause_clock()
        else:
            # 从最小化恢复：如果当前还在学习页，接着跑表
            cur = getattr(self, "_cur_spec", None)
            if cur and cur[0] == "review":
                self.store.quest_start_clock()
        self._refresh_quest_ui()

    def closeEvent(self, e):
        self.store.quest_pause_clock()
        self.store.flush()
        super().closeEvent(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._sync_bg()
        if self.toast_label.isVisible():
            self._place_toast()
