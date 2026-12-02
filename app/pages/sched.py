# -*- coding: utf-8 -*-
"""pages/sched.py - 学习调度（移动端方案 A）：分区卡片 + 圆形步进器 + 分钟胶囊。"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton,
                               QSizePolicy, QVBoxLayout, QWidget)

import theme
import widgets as W
from pages.base import Page, label
from pages.journey_widgets import ToggleSwitch

WEEK = "一二三四五六日"
EASY_LEVELS = ("正常", "减少", "最少")


def _steps_text(steps) -> str:
    return ", ".join(str(int(s)) if float(s).is_integer() else str(s)
                     for s in (steps or []))


def _parse_steps(text: str) -> list[int]:
    out = []
    for part in (text or "").replace("，", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.append(max(1, int(float(part))))
        except ValueError:
            pass
    return out or [1, 10]


class _Chip(QPushButton):
    """长按可删除的胶囊（分钟步骤用）。"""

    def __init__(self, text: str, on_long, parent=None):
        super().__init__(text, parent)
        self._on_long = on_long
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(58, 40)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(600)
        self._timer.timeout.connect(self._fire)

    def _fire(self):
        if self._on_long is not None:
            self._on_long()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._timer.start()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        self._timer.stop()
        super().mouseReleaseEvent(e)


class StepsEditor(QWidget):
    """学习步骤：一排分钟胶囊 + 「＋」，长按胶囊删除。"""

    def __init__(self, page: "SchedPage", values, color: str | None = None,
                 tag_text: str = "", tag_color: str | None = None, on_tag=None,
                 parent=None):
        super().__init__(parent)
        self.page = page
        self.tag_text = tag_text
        self.tag_color = tag_color or W.T["ink3"]
        self.on_tag = on_tag
        self.values = [max(1, int(v)) for v in values] or [1, 10]
        self.color = color or W.T["brand_soft"]
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(6)
        self._render()

    def _render(self):
        while self._lay.count():
            item = self._lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        for v in self.values:
            b = _Chip(f"{v} 分", lambda vv=v: self._remove(vv))
            b.setStyleSheet(
                f"QPushButton{{background:{W.T['paper2']};border:none;border-radius:12px;"
                f"font-size:14px;font-weight:700;color:{W.T['ink']};}}")
            self._lay.addWidget(b)
        add = QPushButton("＋")
        add.setCursor(Qt.PointingHandCursor)
        add.setFixedSize(46, 40)
        add.setStyleSheet(
            f"QPushButton{{background:{self.color};border:none;border-radius:12px;"
            f"font-size:17px;font-weight:700;color:{W.T['deep']};}}")
        add.clicked.connect(self._add)
        self._lay.addWidget(add)
        if self.tag_text:
            self._lay.addWidget(_ScopeTag(self.tag_text, self.tag_color, self.on_tag),
                                0, Qt.AlignVCenter)
        self._lay.addStretch(1)

    def _add(self):
        W.Sheet(self.page, "添加一步（分钟）", on_text=self._append,
                placeholder="例如 30").show_sheet()

    def _append(self, text: str):
        try:
            v = max(1, int(float(text)))
        except ValueError:
            self.page.app.toast("请输入分钟数")
            return
        if v in self.values:
            self.page.app.toast(f"{v} 分钟已经在列表里了")
            return
        self.values.append(v)
        self.values.sort()
        self._render()

    def _remove(self, v: int):
        if len(self.values) <= 1:
            self.page.app.toast("至少保留一步")
            return
        self.values = [x for x in self.values if x != v]
        self._render()
        self.page.app.toast(f"已删除 {v} 分钟")


class _ScopeTag(QPushButton):
    """「全局 / 单独」小标签；单独时可点一下恢复继承。"""

    def __init__(self, text: str, color: str, on_click=None, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(20)
        self.setCursor(Qt.PointingHandCursor if on_click else Qt.ArrowCursor)
        self.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;font-size:12px;"
            f"font-weight:700;color:{color};padding:0 2px;}}"
            f"QPushButton:hover{{color:{W.T['ink']};}}")
        if on_click is not None:
            self.clicked.connect(lambda: on_click())
            self.setToolTip("点一下恢复为继承全局")


class StepperRow(QWidget):
    """一行设置：标题 + 作用域标签 + − 值 +（圆形按钮，38px 触摸区）。"""

    def __init__(self, page: "SchedPage", title: str, value: float, lo: int, hi: int,
                 step: int = 1, unit: str = "", tag_text: str = "",
                 tag_color: str | None = None, on_tag=None, parent=None):
        super().__init__(parent)
        self.page = page
        self.lo, self.hi, self.step, self.unit = lo, hi, step, unit
        self.val = float(value)
        self.setFixedHeight(56)

        hl = QHBoxLayout(self)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)
        t = QLabel(title)
        t.setStyleSheet(f"background:transparent;font-size:15px;color:{W.T['ink']};")
        hl.addWidget(t, 0, Qt.AlignVCenter)
        if tag_text:
            hl.addWidget(_ScopeTag(tag_text, tag_color or W.T["ink3"], on_tag),
                         0, Qt.AlignVCenter)
        hl.addStretch(1)

        self.minus = QPushButton("−")
        self.plus = QPushButton("＋")
        self.value_lb = QPushButton("")
        self.value_lb.setCursor(Qt.PointingHandCursor)
        self.value_lb.setFixedSize(92, 40)
        self.value_lb.clicked.connect(self._ask)
        for b, delta in ((self.minus, -1), (self.plus, 1)):
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(38, 38)
            b.setStyleSheet(
                f"QPushButton{{background:{W.T['paper2']};border:none;border-radius:19px;"
                f"font-size:18px;font-weight:700;color:{W.T['ink2']};}}"
                f"QPushButton:pressed{{background:{W.T['brand_soft']};}}")
            b.clicked.connect(lambda _=False, d=delta: self._nudge(d))
        self.value_lb.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;font-size:17px;"
            f"font-weight:700;color:{W.T['ink']};}}")
        hl.addWidget(self.minus, 0, Qt.AlignVCenter)
        hl.addSpacing(6)
        hl.addWidget(self.value_lb, 0, Qt.AlignVCenter)
        hl.addSpacing(6)
        hl.addWidget(self.plus, 0, Qt.AlignVCenter)
        self._paint()

    # ---- 值 ----
    def value(self) -> int:
        return int(round(self.val))

    def _paint(self):
        text = f"{int(round(self.val))}{self.unit}"
        self.value_lb.setText(text)
        size = 15 if len(text) > 4 else 17
        self.value_lb.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;font-size:{size}px;"
            f"font-weight:700;color:{W.T['ink']};}}")

    def _set(self, v: float):
        self.val = max(self.lo, min(self.hi, v))
        self._paint()

    def _nudge(self, direction: int):
        self._set(self.val + direction * self.step)

    def _ask(self):
        W.Sheet(self.page, self._title(), on_text=self._from_text,
                initial=str(int(round(self.val)))).show_sheet()

    def _title(self) -> str:
        # 标题存在行内第一个 QLabel 上
        for w in self.findChildren(QLabel):
            return w.text()
        return "数值"

    def _from_text(self, text: str):
        try:
            self._set(float(text))
        except ValueError:
            self.page.app.toast("请输入数字")


class EasyDayButton(QPushButton):
    """轻松日的一块：周六/周几 + 当前档位（正常/减少/最少）。

    比原来 7 个 46px 小胶囊更宽、更高；档位直接写在按钮上，并用
    中性色 / 浅品牌色 / 实品牌色三档区分，扫一眼就知道哪几天减量。
    """

    def __init__(self, day: str, parent=None):
        super().__init__("", parent)
        self.day = day
        self.level = 0
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(58)
        self.setMinimumWidth(44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_Hover, True)
        self._refresh_tip()

    def _refresh_tip(self):
        text = f"周{self.day}：{EASY_LEVELS[self.level]}（点一下切换）"
        self.setToolTip(text)
        self.setAccessibleName(f"周{self.day} {EASY_LEVELS[self.level]}")
        self.setAccessibleDescription("点一下切换：正常 → 减少 → 最少")

    def set_level(self, level: int):
        self.level = max(0, min(2, int(level)))
        self._refresh_tip()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        r = QRectF(0.6, 0.6, max(1.0, w - 1.2), max(1.0, h - 1.2))

        if self.level == 2:                 # 最少：实品牌色，最强
            bg, fg = QColor(W.T["brand"]), QColor("#FFFFFF")
            border = QColor(W.T["brand2"])
        elif self.level == 1:               # 减少：浅品牌底 + 品牌描边
            bg, fg = QColor(W.T["brand_soft"]), QColor(W.T["deep"])
            border = QColor(W.T["brand"])
        else:                               # 正常：纸面底 + 细线
            bg, fg = QColor(W.T["panel"]), QColor(W.T["ink"])
            border = QColor(W.T["brand"] if self.underMouse() else W.T["line"])
        if self.isDown():
            bg = bg.darker(106)

        p.setPen(QPen(border, 1.4 if self.level else 1.0))
        p.setBrush(bg)
        p.drawRoundedRect(r, 14, 14)

        f = QFont(theme.FONT)
        f.setPixelSize(15)
        f.setBold(True)
        p.setFont(f)
        p.setPen(fg)
        p.drawText(QRectF(0, 6, w, 22), Qt.AlignCenter, f"周{self.day}")

        f2 = QFont(theme.FONT)
        f2.setPixelSize(12)
        f2.setBold(self.level > 0)
        p.setFont(f2)
        state = QColor(fg)
        if self.level == 0:
            state = QColor(W.T["ink2"])
        p.setPen(state)
        p.drawText(QRectF(0, 30, w, 18), Qt.AlignCenter, EASY_LEVELS[self.level])


class EasyDays(QWidget):
    """轻松日：4 + 3 两行大按钮，点一下在 正常 / 减少 / 最少 之间切换。"""

    def __init__(self, page: "SchedPage", values, parent=None):
        super().__init__(parent)
        self.page = page
        self.values = list(values or [1.0] * 7)
        while len(self.values) < 7:
            self.values.append(1.0)
        self.buttons = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)
        rows = (QHBoxLayout(), QHBoxLayout())
        for row in rows:
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
        for i in range(7):
            b = EasyDayButton(WEEK[i])
            b.clicked.connect(lambda _=False, k=i: self._cycle(k))
            rows[0 if i < 4 else 1].addWidget(b, 1)
            self.buttons.append(b)
        outer.addLayout(rows[0])
        outer.addLayout(rows[1])
        self._paint()

    @staticmethod
    def _level(v: float) -> int:
        return 0 if v >= 0.99 else (1 if v > 0.01 else 2)

    def _cycle(self, i: int):
        self.values[i] = [1.0, 0.5, 0.0][(self._level(self.values[i]) + 1) % 3]
        self._paint()

    def _paint(self):
        for i, b in enumerate(self.buttons):
            b.set_level(self._level(self.values[i]))


class SchedPage(Page):
    def __init__(self, app, deck_id: str | None = None):
        self.deck_id = deck_id
        super().__init__(app)

    def build(self):
        super().build()
        s = self.store
        deck = s.deck(self.deck_id) if self.deck_id else None
        self.cfg = s.deck_config(self.deck_id)
        self.gcfg = s.deck_config(None)
        self.is_deck = bool(self.deck_id and deck)
        self.overrides = dict((deck or {}).get("config") or {}) if self.is_deck else {}
        self.appbar("学习调度", deck["name"] if deck else "全局默认", back=self.app.go_back)
        self.body.setSpacing(12)

        self.add(label("改动立刻生效 · 新评分按新设置算", "sub"))

        # ---------- 学习步骤 ----------
        self.add(self._section("学习步骤", "分钟，按顺序排列；点 ＋ 添加，长按胶囊删除"))
        card = W.Card()
        card.body.setContentsMargins(16, 12, 16, 14)
        self.steps = StepsEditor(self, _parse_steps(_steps_text(self.cfg["learn_steps"])))
        card.body.addWidget(self.steps)
        self.add(card)

        # ---------- 重学步骤 ----------
        self.add(self._section("重学步骤", "答错后重新学习的间隔"))
        card = W.Card()
        card.body.setContentsMargins(16, 12, 16, 14)
        self.relearn = StepsEditor(self,
                                   _parse_steps(_steps_text(self.cfg["relearn_steps"])),
                                   W.T["paper2"])
        card.body.addWidget(self.relearn)
        self.add(card)

        # ---------- 间隔与保持率 ----------
        self.add(self._section("间隔与保持率", "点数值可直接输入"))
        card = W.Card()
        card.body.setContentsMargins(16, 4, 16, 6)
        card.body.setSpacing(0)
        self.grad = StepperRow(self, "毕业间隔", self.cfg["graduating"], 1, 365, 1, " 天")
        self.easy = StepperRow(self, "简单间隔", self.cfg["easy"], 1, 365, 1, " 天")
        self.ret = StepperRow(self, "目标保持率",
                              round(float(self.cfg["retention"]) * 100), 70, 99, 1, " %")
        self.maxiv = StepperRow(self, "最大间隔", self.cfg["max_interval"], 1, 36500, 30, " 天")
        for i, row in enumerate((self.grad, self.easy, self.ret, self.maxiv)):
            if i:
                line = QFrame()
                line.setFixedHeight(1)
                line.setStyleSheet(f"background:{W.T['line']};border:none;")
                card.body.addWidget(line)
            card.body.addWidget(row)
        self.add(card)

        # ---------- 每日上限 ----------
        self.add(self._section("每日上限", "0 表示不限制"))
        card = W.Card()
        card.body.setContentsMargins(16, 4, 16, 6)
        card.body.setSpacing(0)
        self.newday = StepperRow(self, "每日新卡", self.cfg["new_per_day"], 0, 999, 5, " 张")
        self.revday = StepperRow(self, "每日复习", self.cfg["review_per_day"], 0, 9999, 10, " 张")
        card.body.addWidget(self.newday)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background:{W.T['line']};border:none;")
        card.body.addWidget(line)
        card.body.addWidget(self.revday)
        self.add(card)

        # ---------- 轻松日 ----------
        self.add(self._section("轻松日", "点一下切换：正常 → 减少 → 最少"))
        card = W.Card()
        card.body.setContentsMargins(16, 14, 16, 14)
        self.days = EasyDays(self, self.cfg.get("easy_days") or [1.0] * 7)
        card.body.addWidget(self.days)
        self.add(card)

        # ---------- 模糊随机性 ----------
        card = W.Card()
        card.body.setContentsMargins(16, 10, 16, 10)
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 0, 0, 0)
        t = QLabel("模糊随机性")
        t.setStyleSheet(f"background:transparent;font-size:15px;color:{W.T['ink']};")
        hl.addWidget(t, 0, Qt.AlignVCenter)
        hl.addStretch(1)
        self.fuzz = ToggleSwitch(bool(self.cfg.get("fuzz", True)))
        hl.addWidget(self.fuzz, 0, Qt.AlignVCenter)
        card.body.addWidget(row)
        self.add(card)

        self.body.addSpacing(84)      # 给固定底栏留出滚动余量
        self.stretch()
        self._add_footer()

    # ---------- 小块 ----------
    def _section(self, title: str, hint: str = "") -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(2, 2, 2, 0)
        v.setSpacing(1)
        t = QLabel(title)
        t.setStyleSheet(
            f"background:transparent;font-size:14px;"
            f"font-weight:700;color:{W.T['ink']};")
        v.addWidget(t)
        if hint:
            h = QLabel(hint)
            h.setStyleSheet(f"background:transparent;font-size:12px;color:{W.T['ink3']};")
            v.addWidget(h)
        return box

    def _add_footer(self):
        """底部固定「保存」条：不跟内容滚动，随时可点。"""
        # 页面每次 build 都会重来一遍：先把上一条底栏拆掉，避免叠加出好几排
        old = getattr(self, "_foot", None)
        if old is not None:
            self.outer.removeWidget(old)
            old.setParent(None)
            old.deleteLater()
            self._foot = None
        foot = QFrame()
        foot.setObjectName("schedFoot")
        foot.setStyleSheet(
            f"QFrame#schedFoot{{background:{W.T['page']};border:none;}}")
        lay = QHBoxLayout(foot)
        lay.setContentsMargins(16, 8, 16, 12)
        lay.setSpacing(10)
        reset = QPushButton("恢复默认")
        reset.setCursor(Qt.PointingHandCursor)
        reset.setFixedSize(96, 52)
        reset.setStyleSheet(
            f"QPushButton{{background:{W.T['paper2']};border:none;border-radius:14px;"
            f"font-size:14px;font-weight:700;color:{W.T['ink2']};}}"
            f"QPushButton:pressed{{background:{W.T['brand_soft']};}}")
        reset.clicked.connect(self._reset_default)
        lay.addWidget(reset)
        btn = W.PrimaryButton("保存")
        btn.setFixedHeight(52)
        btn.clicked.connect(self._save)
        lay.addWidget(btn, 1)
        self._foot = foot
        self.outer.addWidget(foot)

    # ---------- 恢复默认 ----------
    def _reset_default(self):
        W.Sheet(self, "恢复默认设置？",
                rows=[("确认恢复", self._do_reset)], center=True).show_sheet()

    def _do_reset(self):
        from core import DEFAULT_SCHED
        cfg = dict(DEFAULT_SCHED)
        if self.deck_id:
            self.store.set_deck_config(self.deck_id, **cfg)
        else:
            self.store.set_global_sched(**cfg)
        self.app.toast("已恢复默认设置")
        self.build()

    # ---------- 保存 ----------
    def _save(self):
        cfg = {
            "learn_steps": self.steps.values,
            "relearn_steps": self.relearn.values,
            "graduating": float(self.grad.value()),
            "easy": float(self.easy.value()),
            "retention": round(self.ret.value() / 100.0, 2),
            "new_per_day": int(self.newday.value()),
            "review_per_day": int(self.revday.value()),
            "max_interval": float(self.maxiv.value()),
            "fuzz": bool(self.fuzz.isChecked()),
            "easy_days": [round(float(v), 2) for v in self.days.values],
        }
        if self.deck_id:
            d = self.store.deck(self.deck_id)
            if d is not None:
                diff = {k: v for k, v in cfg.items() if self.gcfg.get(k) != v}
                if diff:
                    d["config"] = diff
                else:
                    d.pop("config", None)
                self.store.save()
            self.app.toast("已保存到本卡包")
        else:
            self.store.set_global_sched(**cfg)
            self.app.toast("已保存为全局默认")
