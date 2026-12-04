# -*- coding: utf-8 -*-
"""Qt Quick 版 FrogLog 的 Python 后端。

只依赖 core/fsrs 这些纯 Python 模块，不 import QtWidgets。
第一阶段先打通：首页统计、卡包列表、复习（QA / 单选 / 多选）、评分。
"""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import QObject, Property, Signal, Slot

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(ROOT_DIR, "app")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from core import Store, now_ms  # noqa: E402
import fsrs as FS  # noqa: E402


class Backend(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.store = Store()
        self._deck_id: str | None = None
        self._deck_name = "全部卡片"
        self._queue: list[dict] = []
        self._index = 0
        self._revealed = False
        self._submitted = False
        self._picked: set[int] = set()
        self._started = now_ms()

    # ---------------------------------------------------------------- 首页
    @Property("QVariantList", notify=changed)
    def decks(self):
        out = []
        for d in self.store.decks:
            did = d.get("id")
            out.append({
                "id": did,
                "name": d.get("name") or "未命名卡包",
                "domain": d.get("domain") or "study",
                "due": len(self.store.due_cards(did)),
                "total": len(self.store.cards_of(did)),
            })
        return out

    @Property(int, notify=changed)
    def dueCount(self) -> int:
        return len(self.store.due_cards())

    @Property(int, notify=changed)
    def todayCount(self) -> int:
        new, rev = self.store.today_counts()
        return new + rev

    @Property(str, notify=changed)
    def todayLine(self) -> str:
        new, rev = self.store.today_counts()
        return f"今天已复习 {new + rev} 张 · 新卡 {new} / 复习 {rev}"

    @Property(int, notify=changed)
    def totalCards(self) -> int:
        return len(self.store.cards)

    @Property(str, notify=changed)
    def greeting(self) -> str:
        return "今天也把青蛙喂饱吧"

    # ---------------------------------------------------------------- 复习
    @Property(str, notify=changed)
    def deckName(self) -> str:
        return self._deck_name

    @Property(str, notify=changed)
    def progressText(self) -> str:
        if not self._queue:
            return "还没有开始"
        return f"{min(self._index + 1, len(self._queue))} / {len(self._queue)}"

    @Property(bool, notify=changed)
    def finished(self) -> bool:
        return bool(self._queue) and self._index >= len(self._queue)

    @Property("QVariantMap", notify=changed)
    def current(self):
        if not self._queue or self._index >= len(self._queue):
            return {}
        c = self._queue[self._index]
        kind = c.get("type") or "qa"
        front = c.get("q") or c.get("front") or ""
        back = c.get("a") or c.get("back") or ""
        options = c.get("options") or []
        answer = c.get("answer") or []
        return {
            "id": c.get("id") or "",
            "type": kind,
            "front": front,
            "back": back,
            "options": options,
            "answer": answer,
            "analysis": c.get("analysis") or "",
            "revealed": self._revealed,
            "submitted": self._submitted,
            "selected": sorted(self._picked),
            "index": self._index + 1,
            "total": len(self._queue),
        }

    @Property(bool, notify=changed)
    def canRate(self) -> bool:
        if not self._queue or self._index >= len(self._queue):
            return False
        c = self._queue[self._index]
        kind = c.get("type") or "qa"
        if kind == "multi":
            return self._submitted
        return self._revealed

    @Slot(str)
    def start(self, deck_id: str = ""):
        self._deck_id = deck_id or None
        if deck_id and deck_id != "__all__":
            d = self.store.deck(deck_id)
            self._deck_name = (d or {}).get("name") or "全部卡片"
            queue = self.store.due_cards(deck_id)
            if not queue:
                queue = self.store.cards_of(deck_id)
        else:
            self._deck_name = "全部卡片"
            queue = self.store.due_cards()
            if not queue:
                queue = list(self.store.cards)
        self._queue = list(queue)
        self._index = 0
        self._revealed = False
        self._submitted = False
        self._picked.clear()
        self._started = now_ms()
        self.changed.emit()

    @Slot(str)
    def startDeck(self, deck_id: str):
        self.start(deck_id)

    @Slot()
    def reveal(self):
        self._revealed = True
        self.changed.emit()

    @Slot(int)
    def pick(self, idx: int):
        c = self.current
        if not c or c.get("type") not in ("single", "multi"):
            return
        if c.get("type") == "single":
            self._picked = {int(idx)}
        else:
            if int(idx) in self._picked:
                self._picked.remove(int(idx))
            else:
                self._picked.add(int(idx))
        self.changed.emit()

    @Slot()
    def submit(self):
        self._submitted = True
        self._revealed = True
        self.changed.emit()

    @Slot(int)
    def rate(self, rating: int):
        if not self.canRate:
            return
        c = self._queue[self._index]
        prev = float(c.get("interval") or 0.0)
        cfg = self.store.sched_cfg(
            c.get("deck_id"), note_id=c.get("note_id"), card_id=c.get("id"))
        res = FS.step(c, int(rating), now_ms(), cfg=cfg)
        was_new = (c.get("state") or ("review" if int(c.get("reps") or 0) else "new")) == "new"
        c.update(
            interval=res["interval"],
            reps=res["reps"],
            ease=c.get("ease", 2.5),
            lapses=res["lapses"],
            due=res["due"],
            last_review=now_ms(),
            state=res["state"],
            step=res["step"],
            stability=res["stability"],
            difficulty=res["difficulty"],
        )
        self.store.add_review(c, int(rating), prev, res["interval"],
                              max(0, now_ms() - self._started))
        self.store.bump_deck_stats(c.get("deck_id"),
                                   was_new=was_new,
                                   was_review=(not was_new), persist=False)
        self.store.save()

        self._index += 1
        self._revealed = False
        self._submitted = False
        self._picked.clear()
        self._started = now_ms()
        self.changed.emit()

    @Slot()
    def restart(self):
        if self._deck_id:
            self.start(self._deck_id)
        else:
            self.start("__all__")
