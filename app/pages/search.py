# -*- coding: utf-8 -*-
"""pages/search.py - 全局搜索：圆桌 / 文件（卡包）/ 卡片。

记忆页的搜索框只是入口，真正的搜索在这里做：输入框固定在顶部，
下面按「圆桌 / 文件 / 卡片」分组出结果；点结果直接进对应的页面。
"""
from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QVBoxLayout, QWidget)

import formatting as F
import widgets as W
from pages.base import Page

MAX_ROUNDS = 30
MAX_DECKS = 40
MAX_CARDS = 60
MAX_RECENT = 8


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
    """搜索结果左侧图标：圆桌=文件夹，文件=清单纸，卡片=小卡片。"""

    def __init__(self, kind: str, size: int = 42, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.width() / 48.0
        p.scale(s, s)

        bg = {"round": "#F6EFDC", "deck": "#F1EFE8"}.get(self.kind, W.T["panel"])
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
    """独立搜索页：固定搜索框 + 分组结果。"""

    SHOW_SCROLLBAR = False

    def __init__(self, app, domain: str | None = None, round_id: str | None = None,
                 query: str = ""):
        self.query = query or ""
        self._scope = None
        saved_recent = app.store.settings.get("recent_search") or []
        if not isinstance(saved_recent, list):
            saved_recent = []
        self._recent = [str(x) for x in
                        (getattr(app, "search_recent", None) or saved_recent)][:MAX_RECENT]
        self._scope_chips: dict = {}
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
        self._ensure_search_bar()
        self._build_scope_bar()
        box = QWidget()
        self._result_lay = QVBoxLayout(box)
        self._result_lay.setContentsMargins(0, 0, 0, 0)
        self._result_lay.setSpacing(8)
        self.add(box)
        self.stretch()
        self._render()
        if not self.query.strip():
            QTimer.singleShot(120, self._focus_input)

    def _ensure_search_bar(self):
        if getattr(self, "input", None) is not None:
            return
        host = QWidget()
        host.setObjectName("searchPageHead")
        lay = QHBoxLayout(host)
        lay.setContentsMargins(20, 2, 20, 8)
        lay.setSpacing(8)

        self.input = QLineEdit()
        self.input.setPlaceholderText("搜索圆桌、文件或卡片")
        self.input.addAction(W.search_icon(), QLineEdit.LeadingPosition)
        self.input.setClearButtonEnabled(True)
        self.input.setFixedHeight(44)
        self.input.setText(self.query)
        self.input.textChanged.connect(self._on_text)
        self.input.returnPressed.connect(self._commit_recent)
        lay.addWidget(self.input, 1)

        self.outer.insertWidget(self.outer.indexOf(self.scroll), host)

    def _focus_input(self):
        try:
            if self.input is None or not self.isVisible():
                return
            self.input.setFocus(Qt.OtherFocusReason)
            self.input.setCursorPosition(len(self.input.text()))
        except RuntimeError:
            pass

    def _build_scope_bar(self):
        wrap = QWidget()
        lay = QHBoxLayout(wrap)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(7)
        self._scope_chips = {}
        items = [(None, "全部")] + [(d["id"], d["name"]) for d in self.store.domains]
        for key, name in items:
            chip = W.Chip(name, on=(key == self._scope))
            chip.clicked.connect(lambda _, k=key: self._set_scope(k))
            self._scope_chips[key] = chip
            lay.addWidget(chip)
        lay.addStretch(1)
        self.add(wrap)

    # ------------------------------------------------------------ 输入
    def _on_text(self, text: str):
        self.query = text
        # 让返回键/离开搜索页时记住当前关键词，回来还能看到同一批结果。
        self.app._cur_spec = ("search", {"query": text})
        self._debounce.start()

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

    def _set_scope(self, key):
        self._scope = key
        for k, chip in self._scope_chips.items():
            chip.set_on(k == key)
        self._render()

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
            self._render_home()
            return

        text_q, tags, states, deck_name = parse_search(q)
        self._doms = {d["id"]: d for d in self.store.domains}
        self._rnds = {r["id"]: r for r in self.store.rounds}
        self._dcks = {d["id"]: d for d in self.store.decks}
        in_scope = lambda did: not self._scope or did == self._scope

        rounds = []
        if text_q:
            for r in self.store.rounds:
                if in_scope(r["domain"]) and text_q in (r.get("name") or "").lower():
                    rounds.append(r)
        decks = []
        for d in self.store.decks:
            if d.get("archived") or not in_scope(d["domain"]):
                continue
            if deck_name and deck_name not in (d.get("name") or "").lower():
                continue
            if text_q and text_q in (d.get("name") or "").lower():
                decks.append(d)
        cards = []
        for c in self.store.cards:
            if c.get("archived"):
                continue
            d = self._dcks.get(c["deck_id"])
            if not d or d.get("archived") or not in_scope(d["domain"]):
                continue
            if deck_name and deck_name not in (d.get("name") or "").lower():
                continue
            if (tags or states) and not card_matches(c, tags, states):
                continue
            if text_q:
                hay = " ".join((c.get("q") or "", c.get("a") or "",
                                c.get("analysis") or "",
                                " ".join(c.get("tags") or []))).lower()
                if text_q not in hay:
                    continue
            cards.append(c)

        n_rounds, n_decks, n_cards = len(rounds), len(decks), len(cards)
        rounds = rounds[:MAX_ROUNDS]
        decks = decks[:MAX_DECKS]
        cards = cards[:MAX_CARDS]
        total = n_rounds + n_decks + n_cards

        head = QLabel(f"“{q}” · {total} 个结果" if total else f"“{q}”")
        head.setTextFormat(Qt.PlainText)
        head.setObjectName("sub")
        self._result_lay.addWidget(head)

        if total == 0:
            self._empty()
            return

        if rounds:
            self._section("圆桌", n_rounds, "只显示前 30 个" if n_rounds > MAX_ROUNDS else "")
            for r in rounds:
                dcount, ccount, _ = self.store.subtree_counts(r["id"])
                sub = f"{self._node_path(r)} · {dcount} 个文件 · {ccount} 张卡片"
                row = ResultRow("round", r.get("name") or "未命名圆桌", sub,
                                lambda rr=r: self._open_round(rr))
                self._result_lay.addWidget(row)

        if decks:
            self._section("文件", n_decks, "只显示前 40 个" if n_decks > MAX_DECKS else "")
            for d in decks:
                n = len(self.store.cards_of(d["id"]))
                sub = f"{self._node_path(d)} · {n} 张卡片"
                row = ResultRow("deck", d.get("name") or "未命名文件", sub,
                                lambda dd=d: self._open_deck(dd))
                self._result_lay.addWidget(row)

        if cards:
            self._section("卡片", n_cards, "只显示前 60 张" if n_cards > MAX_CARDS else "")
            for c in cards:
                d = self._dcks.get(c["deck_id"]) or {}
                sub = self._card_path(c, d)
                title = _plain(c.get("q")) or "（空白卡片）"
                if len(title) > 100:
                    title = title[:100] + "…"
                row = ResultRow("card", title, sub,
                                lambda cc=c: self._open_card(cc))
                self._result_lay.addWidget(row)

        self._result_lay.addStretch(1)

    def _render_home(self):
        s = self.store
        scope = self._scope
        dom = s.domain(scope) if scope else None
        rounds = [r for r in s.rounds if not scope or r["domain"] == scope]
        decks = [d for d in s.decks
                 if not d.get("archived") and (not scope or d["domain"] == scope)]
        deck_ids = {d["id"] for d in decks}
        cards = [c for c in s.active_cards() if c["deck_id"] in deck_ids]

        box = W.Card(flat=True)
        box.body.setContentsMargins(18, 15, 18, 13)
        box.body.setSpacing(9)
        cap = QLabel((dom.get("name") if dom else "") or "全部知识域")
        cap.setTextFormat(Qt.PlainText)
        cap.setStyleSheet(f"color:{W.T['ink2']};font-size:11px;font-weight:600;")
        box.body.addWidget(cap)

        metrics = QWidget()
        ml = QHBoxLayout(metrics)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)
        for i, (n, name) in enumerate(((len(rounds), "圆桌"),
                                       (len(decks), "文件"),
                                       (len(cards), "卡片"))):
            if i:
                div = QFrame()
                div.setFixedWidth(1)
                div.setStyleSheet(f"background:{W.T['line']};")
                ml.addWidget(div)
            col = QVBoxLayout()
            col.setSpacing(1)
            v = QLabel(str(n))
            v.setAlignment(Qt.AlignCenter)
            v.setStyleSheet(f"font-size:22px;font-weight:700;color:{W.T['brand']};")
            c = QLabel(name)
            c.setObjectName("sub")
            c.setAlignment(Qt.AlignCenter)
            col.addWidget(v)
            col.addWidget(c)
            ml.addLayout(col, 1)
        box.body.addWidget(metrics)

        tip = QLabel("输入关键词开始搜索；支持 tag:标签 · is:due · deck:文件")
        tip.setObjectName("sub")
        tip.setWordWrap(True)
        box.body.addWidget(tip)
        self._result_lay.addWidget(box)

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

    def _empty(self):
        box = W.Card(flat=True)
        box.body.setContentsMargins(18, 26, 18, 26)
        t = QLabel("没有找到相关结果")
        t.setAlignment(Qt.AlignCenter)
        t.setStyleSheet("font-size:15px;font-weight:700;")
        tip = QLabel("换个关键词试试；过滤语法要写成 tag:标签 / is:due / deck:文件")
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

    def _open_card(self, c: dict):
        self._remember(self.query)
        self.app.show_page("card_edit", card_id=c["id"])
