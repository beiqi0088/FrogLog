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
