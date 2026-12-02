# -*- coding: utf-8 -*-
"""pages/search.py - 全局搜索：卡包 / 卡组 / 卡片。

记忆页的搜索框只是入口，真正的搜索在这里做：输入框 + 三个标签固定在顶部，
下面只显示当前标签的结果；点结果直接进对应的页面。
"""
from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QVBoxLayout, QWidget)

import formatting as F
import widgets as W
from pages.base import Page

MAX_DECKS = 60
MAX_GROUPS = 80
MAX_CARDS = 80
MAX_RECENT = 8
KINDS = (("deck", "卡包"), ("group", "卡组"), ("card", "卡片"))
KIND_NAMES = dict(KINDS)
KIND_UNITS = {"deck": "个卡包", "group": "个卡组", "card": "张卡片"}


def parse_search(q: str):
    """支持 tag:xxx / is:new|due|suspended|learning|practice / deck:名称。"""
    text, tags, states, deck_name = [], [], [], None
    for tok in (q or "").split():
        low = tok.lower()
        if low.startswith("tag:") and len(tok) > 4:
            tags.append(tok[4:].lower())
        elif low.startswith("is:") and len(tok) > 3:
            states.append(low[3:])
        elif low.startswith("deck:") and len(tok) > 5:
            deck_name = tok[5:].lower()
        else:
            text.append(tok)
    return " ".join(text).lower(), tags, states, deck_name


def card_matches(c: dict, tags, states) -> bool:
    if tags:
        have = {str(t).lower() for t in (c.get("tags") or [])}
        if not all(t in have for t in tags):
            return False
    now = int(time.time() * 1000)
    for st in states:
        if st == "new" and int(c.get("reps") or 0) != 0:
            return False
        if st == "due" and not (c.get("due", 0) <= now
                                and not c.get("suspended")
                                and int(c.get("buried_until") or 0) <= now):
            return False
        if st == "suspended" and not c.get("suspended"):
            return False
        if st == "learning" and c.get("state") not in ("learning", "relearning"):
            return False
        if st == "practice" and not c.get("practice"):
            return False
    return True


def _plain(text: str) -> str:
    return " ".join(F.to_plain(text or "").split())


class ResultIcon(QWidget):
    """搜索结果左侧图标：卡包=清单纸，卡组=叠放卡片，卡片=单张卡。"""

    def __init__(self, kind: str, size: int = 42, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.width() / 48.0
        p.scale(s, s)

        bg = {"round": "#F6EFDC", "deck": "#F1EFE8",
              "group": "#F1ECF7"}.get(self.kind, W.T["panel"])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(QRectF(0, 0, 48, 48), 14, 14)

        if self.kind == "round":
            p.setPen(QPen(QColor("#E2B94F"), 1))
            p.setBrush(QColor("#F5D97E"))
            p.drawRoundedRect(QRectF(9, 14, 30, 22), 4, 4)
            p.drawRoundedRect(QRectF(9, 11, 14, 9), 2.5, 2.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFEDB0"))
            p.drawRoundedRect(QRectF(12, 19.5, 24, 13), 3, 3)
        elif self.kind == "deck":
            p.setBrush(QColor("#FFFFFF"))
            p.setPen(QPen(QColor("#E0DBCC"), 1))
            p.drawRoundedRect(QRectF(13, 11, 22, 27), 4, 4)
            p.setPen(QPen(QColor("#CFC9BA"), 1.6, Qt.SolidLine, Qt.RoundCap))
            for i in range(4):
                y = 19 + i * 4.5
                p.drawLine(int(17), int(y), int(31 if i % 2 == 0 else 28), int(y))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#F0A32E"))
            p.drawEllipse(QRectF(31, 12, 4.4, 4.4))
        elif self.kind == "group":
            p.setPen(QPen(QColor("#D8CEE6"), 1))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(QRectF(15, 12, 22, 24), 3, 3)
            p.drawRoundedRect(QRectF(12, 15, 22, 24), 3, 3)
            p.drawRoundedRect(QRectF(9, 18, 22, 22), 3, 3)
            p.setPen(QPen(QColor("#CFC9BA"), 1.4, Qt.SolidLine, Qt.RoundCap))
            for i in range(3):
                y = 24 + i * 4.2
                p.drawLine(14, int(y), 26 if i != 2 else 22, int(y))
        else:
            p.setBrush(QColor("#FFFFFF"))
            p.setPen(QPen(QColor("#E0DBCC"), 1))
            p.drawRoundedRect(QRectF(11, 10, 26, 28), 4, 4)
            p.setPen(QPen(QColor("#CFC9BA"), 1.5, Qt.SolidLine, Qt.RoundCap))
            for i in range(3):
                y = 18 + i * 5
                p.drawLine(16, int(y), 32 if i != 2 else 26, int(y))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(W.T["accent"]))
            p.drawEllipse(QRectF(30, 32, 5, 5))


class ResultRow(W.ClickFrame):
    """一条搜索结果：图标 + 标题 + 路径/统计 + 右箭头。"""

    def __init__(self, kind: str, title: str, sub: str, on_click, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(12)
        lay.addWidget(ResultIcon(kind), 0, Qt.AlignVCenter)

        col = QVBoxLayout()
        col.setSpacing(3)
        t = W.ElideLabel(title)
        t.setTextFormat(Qt.PlainText)
        t.setStyleSheet("font-size:15.5px;font-weight:700;")
        s = W.ElideLabel(sub)
        s.setTextFormat(Qt.PlainText)
        s.setStyleSheet(f"color:{W.T['ink2']};font-size:12px;")
        col.addWidget(t)
        col.addWidget(s)
        lay.addLayout(col, 1)

        chev = QLabel("›")
        chev.setStyleSheet(f"color:{W.T['ink3']};font-size:19px;")
        lay.addWidget(chev, 0, Qt.AlignVCenter)

        self.clicked.connect(on_click)


class SearchPage(Page):
    """独立搜索页：固定搜索框 + 卡包/卡组/卡片标签。"""

    SHOW_SCROLLBAR = False

    def __init__(self, app, query: str = ""):
        self.query = query or ""
        self._kind = getattr(app, "search_kind", "card")
        if self._kind not in KIND_NAMES:
            self._kind = "card"
        saved_recent = app.store.settings.get("recent_search") or []
        if not isinstance(saved_recent, list):
            saved_recent = []
        self._recent = [str(x) for x in
                        (getattr(app, "search_recent", None) or saved_recent)][:MAX_RECENT]
        self._kind_buttons: dict = {}
        self._result_lay = None
        self._doms: dict = {}
        self._rnds: dict = {}
        self._dcks: dict = {}
        super().__init__(app)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(140)
        self._debounce.timeout.connect(self._render)

    # ------------------------------------------------------------ 构建
    def build(self):
        super().build()
        self.appbar("搜索", back=self.app.go_back)
        self._ensure_header()
        box = QWidget()
        self._result_lay = QVBoxLayout(box)
        self._result_lay.setContentsMargins(0, 0, 0, 0)
        self._result_lay.setSpacing(8)
        self.add(box)
        self.stretch()
        self._render()
        if not self.query.strip():
            QTimer.singleShot(120, self._focus_input)

    def _ensure_header(self):
        if getattr(self, "input", None) is not None:
            return
        host = QWidget()
        host.setObjectName("searchPageHead")
        lay = QVBoxLayout(host)
        # 和上方色带留出呼吸空间（原来只有 2px，贴着标题太挤）
        lay.setContentsMargins(20, 16, 20, 10)
        lay.setSpacing(10)

        self.input = QLineEdit()
        self.input.setPlaceholderText("搜索卡包、卡组或卡片")
        self.input.addAction(W.search_icon(), QLineEdit.LeadingPosition)
        self.input.setClearButtonEnabled(True)
        self.input.setFixedHeight(44)
        self.input.setText(self.query)
        self.input.textChanged.connect(self._on_text)
        self.input.returnPressed.connect(self._commit_recent)
        lay.addWidget(self.input)

        seg = QWidget()
        seg.setObjectName("segWrap")
        seg.setStyleSheet(
            f"QWidget#segWrap{{background:{W.T['paper2']};border-radius:18px;}}")
        sl = QHBoxLayout(seg)
        sl.setContentsMargins(3, 3, 3, 3)
        sl.setSpacing(3)
        for key, name in KINDS:
            b = W.Chip(name, on=(key == self._kind))
            b.clicked.connect(lambda _, k=key: self._set_kind(k))
            self._kind_buttons[key] = b
            sl.addWidget(b, 1)
        lay.addWidget(seg)

        self.outer.insertWidget(self.outer.indexOf(self.scroll), host)

    def _focus_input(self):
        try:
            if self.input is None or not self.isVisible():
                return
            self.input.setFocus(Qt.OtherFocusReason)
            self.input.setCursorPosition(len(self.input.text()))
        except RuntimeError:
            pass

    # ------------------------------------------------------------ 输入
    def _on_text(self, text: str):
        self.query = text
        # 让返回键/离开搜索页时记住当前关键词，回来还能看到同一批结果。
        self.app._cur_spec = ("search", {"query": text})
        self._debounce.start()

    def _set_kind(self, key: str):
        if key not in KIND_NAMES or key == self._kind:
            return
        self._kind = key
        self.app.search_kind = key
        for k, b in self._kind_buttons.items():
            b.set_on(k == key)
        self._render()

    def _commit_recent(self):
        self._remember(self.query)
        self._render()

    def _remember(self, text: str):
        text = (text or "").strip()
        if not text:
            return
        lst = [x for x in self._recent if x != text]
        lst.insert(0, text)
        self._recent = lst[:MAX_RECENT]
        self.app.search_recent = list(self._recent)
        self.store.settings["recent_search"] = list(self._recent)
        self.store.save_deferred()

    def _use_recent(self, text: str):
        if self.input is None:
            return
        self.input.setText(text)
        self.input.setFocus(Qt.OtherFocusReason)
        self.input.setCursorPosition(len(text))

    # ------------------------------------------------------------ 渲染
    def _render(self):
        if self._result_lay is None:
            return
        W.clear_layout(self._result_lay)
        q = (self.query or "").strip()
        if not q:
            for key, name in KINDS:
                b = self._kind_buttons.get(key)
                if b is not None:
                    b.setText(name)
                    b.set_on(key == self._kind)
            self._render_home()
            return

        text_q, tags, states, deck_name = parse_search(q)
        self._doms = {d["id"]: d for d in self.store.domains}
        self._rnds = {r["id"]: r for r in self.store.rounds}
        self._dcks = {d["id"]: d for d in self.store.decks}

        rounds, decks, groups, cards = self._collect(text_q, tags, states, deck_name)
        counts = {"deck": len(rounds) + len(decks),
                  "group": len(groups), "card": len(cards)}
        for key, name in KINDS:
            b = self._kind_buttons.get(key)
            if b is not None:
                b.setText(f"{name} {counts[key]}")
                b.set_on(key == self._kind)

        kind = self._kind
        label = KIND_NAMES[kind]
        total = counts[kind]
        cap = {"deck": MAX_DECKS, "group": MAX_GROUPS, "card": MAX_CARDS}[kind]
        unit = "个结果" if kind == "deck" else KIND_UNITS[kind]
        head_text = f"“{q}” · {total} {unit}" if total else f"“{q}”"
        if total > cap:
            head_text += f" · 仅显示前 {cap}"
        head = QLabel(head_text)
        head.setTextFormat(Qt.PlainText)
        head.setObjectName("sub")
        self._result_lay.addWidget(head)

        if total == 0:
            self._empty(label)
            return

        if kind == "deck":
            # 「卡包」标签同时包含圆桌（文件夹）和卡包，搜索结果不会因为
            # 只想要卡包而丢掉上一层圆桌里的内容。两类都有时才显示小标题。
            both = bool(rounds and decks)
            r_cap = max(1, MAX_DECKS // 2) if both else MAX_DECKS
            shown = 0
            if rounds:
                if both:
                    self._section("圆桌", len(rounds))
                for r in rounds[:r_cap]:
                    dcount, ccount, _ = self.store.subtree_counts(r["id"])
                    row = ResultRow(
                        "round", r.get("name") or "未命名圆桌",
                        f"{self._node_path(r)} · {dcount} 个文件 · {ccount} 张卡片",
                        lambda rr=r: self._open_round(rr))
                    self._result_lay.addWidget(row)
                    shown += 1
            if decks and shown < MAX_DECKS:
                if both:
                    self._section("卡包", len(decks))
                for d in decks[:MAX_DECKS - shown]:
                    n = len(self.store.cards_of(d["id"]))
                    row = ResultRow(
                        "deck", d.get("name") or "未命名卡包",
                        f"{self._node_path(d)} · {n} 张卡片",
                        lambda dd=d: self._open_deck(dd))
                    self._result_lay.addWidget(row)
        elif kind == "group":
            for d, g, n in groups[:MAX_GROUPS]:
                row = ResultRow(
                    "group", g,
                    f"{self._node_path(d)} / {d.get('name') or '未命名卡包'} · {n} 张卡片",
                    lambda dd=d, gg=g: self._open_group(dd, gg))
                self._result_lay.addWidget(row)
        else:
            for c in cards[:MAX_CARDS]:
                d = self._dcks.get(c["deck_id"]) or {}
                title = _plain(c.get("q")) or "（空白卡片）"
                if len(title) > 100:
                    title = title[:100] + "…"
                row = ResultRow("card", title, self._card_path(c, d),
                                lambda cc=c: self._open_card(cc))
                self._result_lay.addWidget(row)

        self._result_lay.addStretch(1)

    def _collect(self, text_q, tags, states, deck_name):
        """一次扫完所有卡包，同时算出三个标签各自的命中。"""
        rounds, decks, groups, cards = [], [], [], []
        if text_q:
            for r in self.store.rounds:
                if text_q in (r.get("name") or "").lower():
                    rounds.append(r)
        for d in self.store.decks:
            if d.get("archived"):
                continue
            name = (d.get("name") or "").lower()
            if deck_name and deck_name not in name:
                continue
            if text_q and text_q in name:
                decks.append(d)
            elif not text_q and deck_name and deck_name in name:
                decks.append(d)

            dcards = self.store.cards_of(d["id"])
            by_group: dict[str, list] = {}
            for c in dcards:
                by_group.setdefault(c.get("group") or "未分组", []).append(c)

            names = set(by_group)
            names.update(g for g in (d.get("groups") or []) if g)
            archived_groups = set(d.get("archived_groups") or [])
            names = {g for g in names if g not in archived_groups}
            order = [g for g in (d.get("group_order") or []) if g in names]
            order += [g for g in names if g not in order]
            for g in order:
                if text_q and text_q not in g.lower():
                    continue
                items = by_group.get(g, [])
                if tags or states:
                    items = [c for c in items if card_matches(c, tags, states)]
                    if not items:
                        continue
                groups.append((d, g, len(items)))

            for c in dcards:
                if (tags or states) and not card_matches(c, tags, states):
                    continue
                if text_q:
                    hay = " ".join((c.get("q") or "", c.get("a") or "",
                                    c.get("analysis") or "",
                                    " ".join(c.get("tags") or []))).lower()
                    if text_q not in hay:
                        continue
                cards.append(c)
        return rounds, decks, groups, cards

    def _render_home(self):
        """首页只保留最近搜索；原来的范围 chips / 统计卡已按需求删除。"""
        if self._recent:
            self._section("最近搜索", len(self._recent))
            grid_host = QWidget()
            grid = QGridLayout(grid_host)
            grid.setContentsMargins(0, 2, 0, 0)
            grid.setHorizontalSpacing(7)
            grid.setVerticalSpacing(7)
            for i, text in enumerate(self._recent):
                label = text if len(text) <= 12 else text[:12] + "…"
                chip = W.Chip(label)
                chip.setToolTip(text)
                chip.clicked.connect(lambda _, t=text: self._use_recent(t))
                grid.addWidget(chip, i // 3, i % 3)
            for col in range(3):
                grid.setColumnStretch(col, 1)
            self._result_lay.addWidget(grid_host)
        self._result_lay.addStretch(1)

    def _empty(self, label: str):
        box = W.Card(flat=True)
        box.body.setContentsMargins(18, 26, 18, 26)
        t = QLabel(f"没有找到相关{label}")
        t.setAlignment(Qt.AlignCenter)
        t.setStyleSheet("font-size:15px;font-weight:700;")
        tip = QLabel("换个关键词，或点上方其他标签看看")
        tip.setObjectName("sub")
        tip.setAlignment(Qt.AlignCenter)
        tip.setWordWrap(True)
        box.body.addWidget(t)
        box.body.addWidget(tip)
        self._result_lay.addWidget(box)

    def _section(self, title: str, count: int, note: str = ""):
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(2, 8, 2, 0)
        lay.setSpacing(7)
        lay.addWidget(W.AccentBar(12, 3), 0, Qt.AlignVCenter)
        t = QLabel(title)
        t.setStyleSheet("font-size:13.5px;font-weight:700;")
        lay.addWidget(t)
        n = QLabel(str(count))
        n.setStyleSheet(
            f"background:{W.T['paper2']};color:{W.T['ink2']};border-radius:9px;"
            "font-size:11.5px;font-weight:600;padding:2px 7px;")
        lay.addWidget(n)
        lay.addStretch(1)
        if note:
            tip = QLabel(note)
            tip.setObjectName("sub")
            lay.addWidget(tip)
        self._result_lay.addWidget(row)

    # ------------------------------------------------------------ 路径
    def _domain_name(self, did: str) -> str:
        d = self._doms.get(did) or {}
        return d.get("name") or "未分类"

    def _parents(self, node: dict) -> list[str]:
        out = []
        seen = set()
        pid = node.get("parent_id")
        while pid and pid in self._rnds and pid not in seen:
            seen.add(pid)
            out.append(self._rnds[pid].get("name") or "")
            pid = self._rnds[pid].get("parent_id")
        out.reverse()
        return out

    def _node_path(self, node: dict) -> str:
        parts = [self._domain_name(node.get("domain"))] + self._parents(node)
        return " / ".join(p for p in parts if p)

    def _card_path(self, c: dict, d: dict) -> str:
        parts = [self._node_path(d), d.get("name") or ""]
        group = c.get("group") or ""
        if group:
            parts.append(group)
        tags = [f"#{t}" for t in (c.get("tags") or [])[:2]]
        path = " / ".join(p for p in parts if p)
        if tags:
            path += " · " + " ".join(tags)
        return path

    # ------------------------------------------------------------ 打开结果
    def _open_round(self, r: dict):
        self._remember(self.query)
        self.app.show_page("library", domain=r["domain"], round_id=r["id"])

    def _open_deck(self, d: dict):
        self._remember(self.query)
        self.app.show_page("deck", deck_id=d["id"])

    def _open_group(self, d: dict, group: str):
        self._remember(self.query)
        self.app.deck_selection[d["id"]] = group
        self.store.save_selection(d["id"], group)
        self.app.show_page("deck", deck_id=d["id"])

    def _open_card(self, c: dict):
        self._remember(self.query)
        self.app.show_page("card_edit", card_id=c["id"])
