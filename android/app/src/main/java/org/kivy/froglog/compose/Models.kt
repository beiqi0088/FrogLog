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
