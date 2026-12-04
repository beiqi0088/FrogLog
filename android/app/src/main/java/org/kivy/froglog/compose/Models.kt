package org.kivy.froglog.compose

import org.json.JSONArray
import org.json.JSONObject

data class Deck(
    val id: String,
    val name: String,
    val due: Int,
    val total: Int,
)

data class HomeData(
    val due: Int,
    val total: Int,
    val today: Int,
    val todayLine: String,
    val decks: List<Deck>,
)

data class ReviewCard(
    val finished: Boolean,
    val deckName: String,
    val progress: String,
    val id: String,
    val type: String,
    val front: String,
    val back: String,
    val options: List<String>,
    val answer: List<Int>,
    val analysis: String,
    val revealed: Boolean,
    val submitted: Boolean,
    val selected: List<Int>,
    val index: Int,
    val total: Int,
) {
    val canRate: Boolean
        get() = !finished && (if (type == "multi" || type == "single") submitted else revealed)
}

data class BrowseCard(
    val id: String,
    val type: String,
    val front: String,
    val due: Long,
    val state: String,
)

data class CardGroup(
    val name: String,
    val cards: List<BrowseCard>,
)

data class DeckBrowse(
    val id: String,
    val name: String,
    val total: Int,
    val groups: List<CardGroup>,
)

data class CardDetail(
    val id: String,
    val deckId: String,
    val group: String,
    val type: String,
    val q: String,
    val a: String,
)

data class SearchHit(
    val id: String,
    val deckId: String,
    val deckName: String,
    val group: String,
    val type: String,
    val front: String,
)

data class SettingsData(
    val theme: String,
    val newPerDay: Int,
    val reviewPerDay: Int,
    val easyDays: List<Double>,
)

data class QuestInfo(
    val state: String,
    val mins: Int,
    val leftMs: Long,
    val elapsedMs: Long,
    val targetMs: Long,
    val running: Boolean,
    val canComplete: Boolean,
    val rewardXp: Int,
    val rewardGold: Int,
)

data class WeekDay(
    val label: String,
    val mins: Int,
    val today: Boolean,
)

data class JourneyData(
    val quest: QuestInfo,
    val frogs: Int,
    val level: Int,
    val xp: Int,
    val xpNeed: Int,
    val gold: Int,
    val streak: Int,
    val accuracy: Int,
    val week: List<WeekDay>,
    val weekTotal: Int,
    val todayNew: Int,
    val todayRev: Int,
)

data class RadarItem(val label: String, val value: Int)

data class TypeStat(val label: String, val value: Int, val count: Int)

data class MonthCell(val day: Int, val count: Int)

data class InsightsData(
    val radar: List<RadarItem>,
    val byType: List<TypeStat>,
    val accuracy: Int,
    val streak: Int,
    val activeDays: Int,
    val month: Int,
    val monthCells: List<MonthCell?>,
    val reviewCount: Int,
)

data class BackupItem(
    val path: String,
    val label: String,
    val sizeLabel: String,
    val cards: Int,
    val kind: String,
    val ok: Boolean,
    val error: String,
)

data class BackupList(
    val items: List<BackupItem>,
    val dir: String,
)

data class TrashItem(
    val id: String,
    val kind: String,
    val title: String,
    val sub: String,
    val at: Long,
)

data class TrashList(
    val count: Int,
    val items: List<TrashItem>,
)

fun parseHome(obj: JSONObject): HomeData {
    val arr: JSONArray = obj.optJSONArray("decks") ?: JSONArray()
    val decks = buildList {
        for (i in 0 until arr.length()) {
            val d = arr.getJSONObject(i)
            add(
                Deck(
                    id = d.optString("id"),
                    name = d.optString("name"),
                    due = d.optInt("due"),
                    total = d.optInt("total"),
                )
            )
        }
    }
    return HomeData(
        due = obj.optInt("due"),
        total = obj.optInt("total"),
        today = obj.optInt("today"),
        todayLine = obj.optString("todayLine"),
        decks = decks,
    )
}

fun parseInts(arr: JSONArray?): List<Int> {
    if (arr == null) return emptyList()
    return buildList {
        for (i in 0 until arr.length()) add(arr.optInt(i))
    }
}

fun parseStrings(arr: JSONArray?): List<String> {
    if (arr == null) return emptyList()
    return buildList {
        for (i in 0 until arr.length()) add(arr.optString(i))
    }
}

fun parseCard(obj: JSONObject): ReviewCard = ReviewCard(
    finished = obj.optBoolean("finished", false),
    deckName = obj.optString("deckName"),
    progress = obj.optString("progress"),
    id = obj.optString("id"),
    type = obj.optString("type", "qa"),
    front = obj.optString("front"),
    back = obj.optString("back"),
    options = parseStrings(obj.optJSONArray("options")),
    answer = parseInts(obj.optJSONArray("answer")),
    analysis = obj.optString("analysis"),
    revealed = obj.optBoolean("revealed"),
    submitted = obj.optBoolean("submitted"),
    selected = parseInts(obj.optJSONArray("selected")),
    index = obj.optInt("index"),
    total = obj.optInt("total"),
)

fun parseBrowse(obj: JSONObject): DeckBrowse {
    val groupsArr = obj.optJSONArray("groups") ?: JSONArray()
    val groups = buildList {
        for (i in 0 until groupsArr.length()) {
            val g = groupsArr.getJSONObject(i)
            val cardsArr = g.optJSONArray("cards") ?: JSONArray()
            val cards = buildList {
                for (j in 0 until cardsArr.length()) {
                    val c = cardsArr.getJSONObject(j)
                    add(
                        BrowseCard(
                            id = c.optString("id"),
                            type = c.optString("type", "qa"),
                            front = c.optString("front"),
                            due = c.optLong("due"),
                            state = c.optString("state"),
                        )
                    )
                }
            }
            add(CardGroup(g.optString("name"), cards))
        }
    }
    return DeckBrowse(
        id = obj.optString("id"),
        name = obj.optString("name"),
        total = obj.optInt("total"),
        groups = groups,
    )
}

fun parseCardDetail(obj: JSONObject): CardDetail = CardDetail(
    id = obj.optString("id"),
    deckId = obj.optString("deckId"),
    group = obj.optString("group"),
    type = obj.optString("type", "qa"),
    q = obj.optString("q"),
    a = obj.optString("a"),
)

fun parseSearch(obj: JSONObject): List<SearchHit> {
    val arr = obj.optJSONArray("results") ?: JSONArray()
    return buildList {
        for (i in 0 until arr.length()) {
            val c = arr.getJSONObject(i)
            add(
                SearchHit(
                    id = c.optString("id"),
                    deckId = c.optString("deckId"),
                    deckName = c.optString("deckName"),
                    group = c.optString("group"),
                    type = c.optString("type", "qa"),
                    front = c.optString("front"),
                )
            )
        }
    }
}

fun parseSettings(obj: JSONObject): SettingsData {
    val arr = obj.optJSONArray("easyDays") ?: JSONArray()
    val easy = buildList {
        for (i in 0 until arr.length()) add(arr.optDouble(i, 1.0))
    }
    return SettingsData(
        theme = obj.optString("theme", "anki-lagoon"),
        newPerDay = obj.optInt("newPerDay", 20),
        reviewPerDay = obj.optInt("reviewPerDay", 200),
        easyDays = if (easy.size >= 7) easy.take(7) else easy + List(7 - easy.size) { 1.0 },
    )
}

fun parseJourney(obj: JSONObject): JourneyData {
    val q = obj.optJSONObject("quest") ?: JSONObject()
    val r = q.optJSONObject("reward") ?: JSONObject()
    val weekArr = obj.optJSONArray("week") ?: JSONArray()
    val week = buildList {
        for (i in 0 until weekArr.length()) {
            val d = weekArr.getJSONObject(i)
            add(
                WeekDay(
                    label = d.optString("label"),
                    mins = d.optInt("mins"),
                    today = d.optBoolean("today"),
                )
            )
        }
    }
    return JourneyData(
        quest = QuestInfo(
            state = q.optString("state", "idle"),
            mins = q.optInt("mins", 25),
            leftMs = q.optLong("leftMs"),
            elapsedMs = q.optLong("elapsedMs"),
            targetMs = q.optLong("targetMs"),
            running = q.optBoolean("running"),
            canComplete = q.optBoolean("canComplete"),
            rewardXp = r.optInt("xp"),
            rewardGold = r.optInt("gold"),
        ),
        frogs = obj.optInt("frogs"),
        level = obj.optInt("level", 1),
        xp = obj.optInt("xp"),
        xpNeed = obj.optInt("xpNeed", 100),
        gold = obj.optInt("gold"),
        streak = obj.optInt("streak"),
        accuracy = obj.optInt("accuracy"),
        week = week,
        weekTotal = obj.optInt("weekTotal"),
        todayNew = obj.optInt("todayNew"),
        todayRev = obj.optInt("todayRev"),
    )
}

fun parseInsights(obj: JSONObject): InsightsData {
    val radarArr = obj.optJSONArray("radar") ?: JSONArray()
    val radar = buildList {
        for (i in 0 until radarArr.length()) {
            val r = radarArr.getJSONObject(i)
            add(RadarItem(r.optString("label"), r.optInt("value")))
        }
    }
    val typeArr = obj.optJSONArray("byType") ?: JSONArray()
    val byType = buildList {
        for (i in 0 until typeArr.length()) {
            val t = typeArr.getJSONObject(i)
            add(TypeStat(t.optString("label"), t.optInt("value"), t.optInt("count")))
        }
    }
    val monthArr = obj.optJSONArray("monthCells") ?: JSONArray()
    val monthCells = buildList<MonthCell?> {
        for (i in 0 until monthArr.length()) {
            if (monthArr.isNull(i)) {
                add(null)
            } else {
                val c = monthArr.getJSONObject(i)
                add(MonthCell(c.optInt("day"), c.optInt("count")))
            }
        }
    }
    return InsightsData(
        radar = radar,
        byType = byType,
        accuracy = obj.optInt("accuracy"),
        streak = obj.optInt("streak"),
        activeDays = obj.optInt("activeDays"),
        month = obj.optInt("month"),
        monthCells = monthCells,
        reviewCount = obj.optInt("reviewCount"),
    )
}

fun parseBackups(obj: JSONObject): BackupList {
    val arr = obj.optJSONArray("items") ?: JSONArray()
    val items = buildList {
        for (i in 0 until arr.length()) {
            val b = arr.getJSONObject(i)
            add(
                BackupItem(
                    path = b.optString("path"),
                    label = b.optString("label"),
                    sizeLabel = b.optString("sizeLabel"),
                    cards = b.optInt("cards"),
                    kind = b.optString("kind"),
                    ok = b.optBoolean("ok"),
                    error = b.optString("error"),
                )
            )
        }
    }
    return BackupList(items = items, dir = obj.optString("dir"))
}

fun parseTrash(obj: JSONObject): TrashList {
    val arr = obj.optJSONArray("items") ?: JSONArray()
    val items = buildList {
        for (i in 0 until arr.length()) {
            val t = arr.getJSONObject(i)
            add(
                TrashItem(
                    id = t.optString("id"),
                    kind = t.optString("kind"),
                    title = t.optString("title"),
                    sub = t.optString("sub"),
                    at = t.optLong("at"),
                )
            )
        }
    }
    return TrashList(count = obj.optInt("count", items.size), items = items)
}
