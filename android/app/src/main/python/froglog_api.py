# -*- coding: utf-8 -*-
"""Compose 版 FrogLog 的 Python API。

Kotlin 侧只通过 JSON 字符串调用，不依赖 Qt。
"""
from __future__ import annotations

import html
import json
import os
import re

from core import DEFAULT_EASE, Store, now_ms, retention, uid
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


def _to_editor(text: str | None) -> str:
    """把卡片 HTML 变成编辑框里的纯文本 + [[挖空]] 标记。"""
    s = text or ""
    s = re.sub(
        r'<span class="cloze(?: g\d)?">(.*?)</span>',
        lambda m: "[[" + re.sub(r"<[^>]+>", "", html.unescape(m.group(1))) + "]]",
        s,
        flags=re.S,
    )
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)


def _to_html(text: str) -> str:
    """纯文本 + [[挖空]] 标记 → 卡片 HTML。"""
    s = html.escape(text or "", quote=False)
    s = re.sub(
        r"\[\[(.*?)\]\]",
        lambda m: '<span class="cloze">' + m.group(1) + "</span>",
        s,
        flags=re.S,
    )
    return s.replace("\n", "<br>")


def browse(deck_id: str) -> str:
    s = _store_or_raise()
    deck = s.deck(deck_id) or {}
    cards = [c for c in s.cards_of(deck_id) if not c.get("archived")]
    ordered = list(deck.get("groups") or [])
    for c in cards:
        g = c.get("group") or "未分组"
        if g not in ordered:
            ordered.append(g)
    groups = []
    for g in ordered:
        items = []
        for c in cards:
            if (c.get("group") or "未分组") != g:
                continue
            items.append({
                "id": c.get("id") or "",
                "type": c.get("type") or "qa",
                "front": _to_editor(c.get("q") or ""),
                "due": int(c.get("due") or 0),
                "state": c.get("state") or "",
            })
        if items:
            groups.append({"name": g, "cards": items})
    return _dumps({
        "id": deck.get("id") or deck_id,
        "name": deck.get("name") or "卡包",
        "total": len(cards),
        "groups": groups,
    })


def card_detail(card_id: str) -> str:
    s = _store_or_raise()
    c = s.card(card_id)
    if not c:
        return _dumps({"error": "卡片不存在"})
    return _dumps({
        "id": c.get("id") or "",
        "deckId": c.get("deck_id") or "",
        "group": c.get("group") or "未分组",
        "type": c.get("type") or "qa",
        "q": _to_editor(c.get("q") or ""),
        "a": _to_editor(c.get("a") or ""),
    })


def card_save(card_id: str, q: str, a: str) -> str:
    s = _store_or_raise()
    c = s.card(card_id)
    if not c:
        return _dumps({"error": "卡片不存在"})
    c["q"] = _to_html(q)
    c["a"] = _to_html(a)
    # Compose 第一版编辑的是 QA 文本；选项/答案保留原值
    s.save()
    return card_detail(card_id)


def card_create(deck_id: str, group: str) -> str:
    s = _store_or_raise()
    deck = s.deck(deck_id) or (s.decks[0] if s.decks else {})
    g = group or (deck.get("groups") or ["未分组"])[0]
    t = now_ms()
    c = {
        "id": uid("c_"),
        "deck_id": deck.get("id") or deck_id,
        "group": g,
        "type": "qa", "q": "", "a": "", "options": [], "answer": [],
        "analysis": "", "tags": [], "created": t, "due": t,
        "interval": 0.0, "reps": 0, "ease": DEFAULT_EASE, "lapses": 0,
        "last_review": None, "suspended": False, "archived": False,
    }
    s.cards.append(c)
    groups = deck.setdefault("groups", [])
    if g not in groups:
        groups.append(g)
    order = deck.setdefault("group_order", [])
    if g not in order:
        order.append(g)
    s.save()
    s._ensure_indexes()
    return card_detail(c["id"])


def search(query: str) -> str:
    s = _store_or_raise()
    needle = (query or "").strip().lower()
    if not needle:
        return _dumps({"query": "", "results": []})
    results = []
    for c in s.cards:
        if c.get("archived"):
            continue
        front = _to_editor(c.get("q") or "")
        back = _to_editor(c.get("a") or "")
        if needle not in (front + "\n" + back).lower():
            continue
        deck = s.deck(c.get("deck_id")) or {}
        results.append({
            "id": c.get("id") or "",
            "deckId": c.get("deck_id") or "",
            "deckName": deck.get("name") or "",
            "group": c.get("group") or "未分组",
            "type": c.get("type") or "qa",
            "front": front,
        })
        if len(results) >= 200:
            break
    return _dumps({"query": query, "results": results})


def settings_data() -> str:
    s = _store_or_raise()
    cfg = s.deck_config(None)
    easy = list(cfg.get("easy_days") or [1.0] * 7)
    while len(easy) < 7:
        easy.append(1.0)
    return _dumps({
        "theme": (s.settings.get("theme") or "anki-lagoon"),
        "newPerDay": int(cfg.get("new_per_day") or 20),
        "reviewPerDay": int(cfg.get("review_per_day") or 200),
        "easyDays": easy[:7],
    })


def settings_save(new_per_day: int, review_per_day: int, easy_days: str) -> str:
    s = _store_or_raise()
    try:
        values = [float(x) for x in easy_days.split(",")]
    except Exception:
        values = [1.0] * 7
    while len(values) < 7:
        values.append(1.0)
    values = [v if v in (0.0, 0.5, 1.0) else 1.0 for v in values[:7]]
    s.set_global_sched(
        new_per_day=max(0, int(new_per_day)),
        review_per_day=max(0, int(review_per_day)),
        easy_days=values,
    )
    return settings_data()


def journey() -> str:
    s = _store_or_raise()
    q = s.quest
    status = q.get("status") or "idle"
    has_progress = bool(q.get("claimed_at")) and status != "done"
    running = s.quest_running()
    left = s.quest_left_ms()
    elapsed = s.quest_elapsed()
    target = int(q.get("target_ms") or 0)
    if status == "done":
        state = "done"
    elif running:
        state = "running"
    elif has_progress:
        state = "paused"
    else:
        state = "idle"
    g = s.game
    reviews = s.live_reviews()
    remembered = sum(1 for r in reviews if int(r.get("rating") or 0) >= 2)
    accuracy = round(remembered / len(reviews) * 100) if reviews else 0

    import time as _time
    now = _time.localtime()
    days = []
    per = s.study_by_day()
    names = "一二三四五六日"
    for i in range(6, -1, -1):
        d = _time.localtime(_time.mktime(
            (now.tm_year, now.tm_mon, now.tm_mday - i, 0, 0, 0, 0, 0, -1)))
        key = _time.strftime("%Y-%m-%d", d)
        days.append({
            "label": names[d.tm_wday],
            "mins": int(per.get(key, 0)),
            "today": i == 0,
        })
    week_total = sum(x["mins"] for x in days)
    return _dumps({
        "quest": {
            "state": state,
            "mins": int(q.get("mins") or 25),
            "leftMs": int(left),
            "elapsedMs": int(elapsed),
            "targetMs": target,
            "running": running,
            "canComplete": state != "done" and has_progress and left <= 0,
            "reward": q.get("reward") or {},
        },
        "frogs": s.frogs_eaten(),
        "level": int(g.get("lv") or 1),
        "xp": int(g.get("xp") or 0),
        "xpNeed": s.xp_need(),
        "gold": int(g.get("gold") or 0),
        "streak": int(g.get("streak") or 0),
        "accuracy": accuracy,
        "week": days,
        "weekTotal": week_total,
        "todayNew": int(s.today_counts()[0]),
        "todayRev": int(s.today_counts()[1]),
    })


def quest_start(mins: int = 25) -> str:
    s = _store_or_raise()
    if not s.quest_has_progress():
        s.quest_claim(int(mins))
    else:
        s.quest_resume()
    s.quest_start_clock()
    return journey()


def quest_pause() -> str:
    s = _store_or_raise()
    s.quest_pause()
    return journey()


def quest_complete() -> str:
    s = _store_or_raise()
    if s.quest.get("status") != "active":
        s.quest_resume()
    s.quest_complete()
    return journey()


def quest_reset() -> str:
    s = _store_or_raise()
    s.quest_reset()
    return journey()


def insights() -> str:
    s = _store_or_raise()
    cards = s.cards
    reviews = s.live_reviews()
    now = now_ms()
    reviewed = [c for c in cards if c.get("last_review")]
    keep = round(sum(retention(c, now) for c in reviewed) / len(reviewed) * 100) if reviewed else 0
    remembered = sum(1 for r in reviews if int(r.get("rating") or 0) >= 2)
    accuracy = round(remembered / len(reviews) * 100) if reviews else 0
    days = {__import__("time").strftime(
        "%Y-%m-%d", __import__("time").localtime((r.get("at") or 0) / 1000))
        for r in reviews}
    import time as _time
    streak = 0
    cur = _time.time()
    while _time.strftime("%Y-%m-%d", _time.localtime(cur)) in days:
        streak += 1
        cur -= 86400
    active_days = len(days)
    consistency = min(100, streak * 5 + active_days * 3) if reviews else 0
    mastered = sum(1 for c in cards if int(c.get("reps") or 0) >= 4
                   and float(c.get("interval") or 0) >= 30)
    studied = [c for c in cards if int(c.get("reps") or 0) > 0]
    stability = 0
    if studied:
        ease = sum(float(c.get("ease") or 2.5) for c in studied) / len(studied)
        stability = max(0, min(100, round((ease - 1.3) / 1.7 * 100)))
    today0 = _time.mktime(_time.localtime()[:3] + (0, 0, 0, 0, 0, -1)) * 1000
    buckets = {}
    for c in cards:
        d = int((int(c.get("due") or 0) - today0) // 86_400_000)
        if 0 <= d < 30:
            buckets[d] = buckets.get(d, 0) + 1
    counts = [buckets.get(i, 0) for i in range(30)]
    mean = sum(counts) / len(counts)
    peak = max(counts)
    balance = 100 if peak <= 0 else max(0, min(100, round(100 * (1 - (peak - mean) / peak))))
    radar = [
        {"label": "保持", "value": keep},
        {"label": "准确", "value": accuracy},
        {"label": "掌握", "value": round(mastered / len(cards) * 100) if cards else 0},
        {"label": "坚持", "value": consistency},
        {"label": "均衡", "value": balance},
        {"label": "稳定", "value": stability},
    ]

    agg = {}
    for r in reviews:
        c = s.card(r.get("card_id"))
        if not c:
            continue
        k = c.get("type") or "qa"
        n, ok = agg.get(k, (0, 0))
        agg[k] = (n + 1, ok + (1 if int(r.get("rating") or 0) >= 2 else 0))
    names = {"qa": "问答题", "single": "单选题", "multi": "多选题"}
    by_type = []
    for k in ("qa", "single", "multi"):
        n, ok = agg.get(k, (0, 0))
        by_type.append({"label": names[k], "value": round(ok / n * 100) if n else 0,
                        "count": n})

    import calendar
    tm = _time.localtime()
    counts_day = {}
    for r in reviews:
        rt = _time.localtime((r.get("at") or 0) / 1000)
        if rt.tm_year == tm.tm_year and rt.tm_mon == tm.tm_mon:
            counts_day[rt.tm_mday] = counts_day.get(rt.tm_mday, 0) + 1
    first_wd = _time.localtime(_time.mktime(
        (tm.tm_year, tm.tm_mon, 1, 0, 0, 0, 0, 0, -1))).tm_wday
    ndays = calendar.monthrange(tm.tm_year, tm.tm_mon)[1]
    month_cells = [None] * first_wd + [
        {"day": d, "count": counts_day.get(d, 0)} for d in range(1, ndays + 1)
    ]
    while len(month_cells) % 7:
        month_cells.append(None)

    return _dumps({
        "radar": radar,
        "byType": by_type,
        "accuracy": accuracy,
        "streak": streak,
        "activeDays": active_days,
        "month": tm.tm_mon,
        "monthCells": month_cells,
        "reviewCount": len(reviews),
    })


def backups() -> str:
    s = _store_or_raise()
    import backup as B
    items = []
    for it in B.list_snapshots(s):
        items.append({
            "path": it.get("path") or "",
            "mtime": int(it.get("mtime") or 0),
            "size": int(it.get("size") or 0),
            "cards": int(it.get("cards") or 0),
            "decks": int(it.get("decks") or 0),
            "kind": it.get("kind") or "",
            "ok": bool(it.get("ok")),
            "error": it.get("error") or "",
            "label": B.fmt_time(float(it.get("mtime") or 0)),
            "sizeLabel": B.fmt_size(int(it.get("size") or 0)),
        })
    return _dumps({"items": items, "dir": B.backup_dir(s)})


def backup_create() -> str:
    s = _store_or_raise()
    import backup as B
    B.create_snapshot(s, "manual")
    return backups()


def backup_restore(path: str) -> str:
    s = _store_or_raise()
    import backup as B
    ok, msg = B.restore(s, path)
    if ok:
        s._ensure_indexes()
    return _dumps({"ok": ok, "message": msg, "data": json.loads(backups())})


def backup_delete(path: str) -> str:
    s = _store_or_raise()
    import backup as B
    ok, msg = B.delete_snapshot(s, path)
    return _dumps({"ok": ok, "message": msg, "data": json.loads(backups())})


def export_state() -> str:
    s = _store_or_raise()
    return s.export_bytes(bump=False).decode("utf-8")


def import_state(text: str) -> str:
    s = _store_or_raise()
    ok, msg = s.import_bytes((text or "").encode("utf-8"), force=True)
    if ok:
        s._ensure_indexes()
    return _dumps({"ok": ok, "message": msg})


def _sync_cfg() -> dict:
    s = _store_or_raise()
    settings = s.state.setdefault("settings", {})
    cfg = settings.setdefault("sync", {})
    cfg.setdefault("provider", "lan")
    cfg.setdefault("lan", {"url": "", "token": ""})
    cfg.setdefault("webdav", {"url": "", "user": "", "password": ""})
    cfg.setdefault("s3", {
        "endpoint": "", "region": "us-east-1", "bucket": "",
        "key": "flocard/state.json", "access": "", "secret": "",
        "path_style": True,
    })
    return cfg


def sync_get() -> str:
    return _dumps(_sync_cfg())


def sync_save(config_json: str) -> str:
    s = _store_or_raise()
    cfg = _sync_cfg()
    try:
        incoming = json.loads(config_json or "{}")
    except Exception:
        incoming = {}
    if isinstance(incoming, dict):
        for key in ("provider", "lan", "webdav", "s3"):
            if key in incoming:
                if key == "provider":
                    cfg[key] = str(incoming[key])
                elif isinstance(incoming[key], dict):
                    cfg.setdefault(key, {}).update(incoming[key])
    s.save()
    return sync_get()


def sync_plan() -> str:
    s = _store_or_raise()
    import sync as S
    try:
        p = S.plan_sync(s, _sync_cfg())
        return _dumps({
            "ok": True,
            "action": p.get("action"),
            "local": int(p.get("local") or 0),
            "remote": int(p.get("remote") or 0),
            "localCards": int(p.get("local_cards") or 0),
            "remoteCards": int(p.get("remote_cards") or 0),
        })
    except Exception as e:
        return _dumps({"ok": False, "message": str(e)})


def sync_do(mode: str = "auto") -> str:
    s = _store_or_raise()
    import sync as S
    try:
        msg = S.do_sync(s, _sync_cfg(), mode)
        return _dumps({"ok": True, "message": msg})
    except S.SyncConflict as e:
        return _dumps({
            "ok": False,
            "conflict": True,
            "message": "本地和云端都改了，需要选择上传或下载",
            "local": int(getattr(e, "local", 0)),
            "remote": int(getattr(e, "remote", 0)),
        })
    except Exception as e:
        return _dumps({"ok": False, "message": str(e)})


def trash_list() -> str:
    s = _store_or_raise()
    items = []
    for it in s.trash:
        items.append({
            "id": it.get("id") or "",
            "kind": it.get("kind") or "",
            "title": it.get("title") or "",
            "sub": it.get("sub") or "",
            "at": int(it.get("at") or 0),
        })
    return _dumps({"count": len(items), "items": items})


def trash_restore(tid: str) -> str:
    s = _store_or_raise()
    ok, msg = s.trash_restore(tid)
    if ok:
        s._ensure_indexes()
    return _dumps({"ok": ok, "message": msg, "data": json.loads(trash_list())})


def trash_purge(tid: str) -> str:
    s = _store_or_raise()
    ok = s.trash_purge(tid)
    return _dumps({"ok": ok, "message": "已彻底删除" if ok else "没找到",
                   "data": json.loads(trash_list())})


def trash_clear() -> str:
    s = _store_or_raise()
    n = s.trash_clear()
    return _dumps({"ok": True, "message": f"已清空 {n} 条", "data": json.loads(trash_list())})


def card_delete(card_id: str) -> str:
    s = _store_or_raise()
    c = s.card(card_id)
    if not c:
        return _dumps({"ok": False, "message": "卡片不存在"})
    n = s.delete_cards([card_id])
    s._ensure_indexes()
    return _dumps({"ok": n > 0, "message": "已放入回收站" if n else "删除失败"})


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
        "front": _to_editor(c.get("q") or ""),
        "back": _to_editor(c.get("a") or ""),
        "options": [_to_editor(x) for x in (c.get("options") or [])],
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
