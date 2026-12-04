# -*- coding: utf-8 -*-
"""Compose 版 FrogLog 的 Python API。

Kotlin 侧只通过 JSON 字符串调用，不依赖 Qt。
"""
from __future__ import annotations

import json
import os

from core import Store, now_ms
import fsrs as FS

_store: Store | None = None
_deck_id: str | None = None
_deck_name = "全部卡片"
_queue: list[dict] = []
_index = 0
_revealed = False
_submitted = False
_picked: set[int] = set()
_started = 0


def _dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _store_or_raise() -> Store:
    if _store is None:
        raise RuntimeError("froglog_api.init() 还没调用")
    return _store


def init(path: str) -> str:
    global _store
    data_dir = os.path.join(path, "FloCardLite")
    os.makedirs(data_dir, exist_ok=True)
    _store = Store(os.path.join(data_dir, "state.json"))
    return home()


def home() -> str:
    s = _store_or_raise()
    new, rev = s.today_counts()
    decks = []
    for d in s.decks:
        did = d.get("id")
        decks.append({
            "id": did,
            "name": d.get("name") or "未命名卡包",
            "domain": d.get("domain") or "study",
            "due": len(s.due_cards(did)),
            "total": len(s.cards_of(did)),
        })
    return _dumps({
        "due": len(s.due_cards()),
        "total": len(s.cards),
        "today": new + rev,
        "todayLine": f"今天已复习 {new + rev} 张 · 新卡 {new} / 复习 {rev}",
        "decks": decks,
    })


def _card_payload() -> dict:
    if not _queue or _index >= len(_queue):
        return {"finished": True}
    c = _queue[_index]
    return {
        "finished": False,
        "deckName": _deck_name,
        "progress": f"{min(_index + 1, len(_queue))} / {len(_queue)}",
        "id": c.get("id") or "",
        "type": c.get("type") or "qa",
        "front": c.get("q") or c.get("front") or "",
        "back": c.get("a") or c.get("back") or "",
        "options": c.get("options") or [],
        "answer": c.get("answer") or [],
        "analysis": c.get("analysis") or "",
        "revealed": _revealed,
        "submitted": _submitted,
        "selected": sorted(_picked),
        "index": _index + 1,
        "total": len(_queue),
    }


def start(deck_id: str = "") -> str:
    global _deck_id, _deck_name, _queue, _index, _revealed, _submitted, _picked, _started
    s = _store_or_raise()
    _deck_id = deck_id or None
    if deck_id and deck_id != "__all__":
        d = s.deck(deck_id)
        _deck_name = (d or {}).get("name") or "全部卡片"
        queue = s.due_cards(deck_id) or s.cards_of(deck_id)
    else:
        _deck_name = "全部卡片"
        queue = s.due_cards() or list(s.cards)
    _queue = list(queue)
    _index = 0
    _revealed = False
    _submitted = False
    _picked = set()
    _started = now_ms()
    return _dumps(_card_payload())


def reveal() -> str:
    global _revealed
    _revealed = True
    return _dumps(_card_payload())


def pick(idx: int) -> str:
    global _picked
    if not _queue or _index >= len(_queue):
        return _dumps({"finished": True})
    c = _queue[_index]
    kind = c.get("type") or "qa"
    if kind == "single":
        _picked = {int(idx)}
    elif kind == "multi":
        if int(idx) in _picked:
            _picked.remove(int(idx))
        else:
            _picked.add(int(idx))
    return _dumps(_card_payload())


def submit() -> str:
    global _submitted, _revealed
    _submitted = True
    _revealed = True
    return _dumps(_card_payload())


def rate(rating: int) -> str:
    global _index, _revealed, _submitted, _picked, _started
    s = _store_or_raise()
    if not _queue or _index >= len(_queue):
        return _dumps({"finished": True})
    kind = _queue[_index].get("type") or "qa"
    if kind in ("single", "multi") and not _submitted:
        return _dumps(_card_payload())
    if kind == "qa" and not _revealed:
        return _dumps(_card_payload())

    c = _queue[_index]
    prev = float(c.get("interval") or 0.0)
    cfg = s.sched_cfg(c.get("deck_id"), note_id=c.get("note_id"), card_id=c.get("id"))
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
    s.add_review(c, int(rating), prev, res["interval"], max(0, now_ms() - _started))
    s.bump_deck_stats(c.get("deck_id"), was_new=was_new, was_review=not was_new, persist=False)
    s.save()

    _index += 1
    _revealed = False
    _submitted = False
    _picked = set()
    _started = now_ms()
    return _dumps(_card_payload())


def restart() -> str:
    return start(_deck_id or "__all__")
