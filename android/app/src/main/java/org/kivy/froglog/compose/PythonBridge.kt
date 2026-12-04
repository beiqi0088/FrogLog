package org.kivy.froglog.compose

import android.content.Context
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject

object PythonBridge {
    @Volatile
    private var module: PyObject? = null
    @Volatile
    private var initialized = false

    @Synchronized
    fun init(context: Context) {
        if (initialized) return
        if (!Python.isStarted()) {
            Python.start(AndroidPlatform(context.applicationContext))
        }
        val py = Python.getInstance()
        val m = py.getModule("froglog_api")
        m.callAttr("init", context.filesDir.absolutePath)
        module = m
        initialized = true
    }

    private fun call(name: String, vararg args: Any?): JSONObject {
        val m = module ?: error("PythonBridge 还没初始化")
        return JSONObject(m.callAttr(name, *args).toString())
    }

    fun home(): JSONObject = call("home")
    fun browse(deckId: String): JSONObject = call("browse", deckId)
    fun cardDetail(cardId: String): JSONObject = call("card_detail", cardId)
    fun cardSave(cardId: String, q: String, a: String): JSONObject =
        call("card_save", cardId, q, a)
    fun cardCreate(deckId: String, group: String): JSONObject =
        call("card_create", deckId, group)
    fun cardDelete(cardId: String): JSONObject = call("card_delete", cardId)
    fun search(query: String): JSONObject = call("search", query)
    fun settings(): JSONObject = call("settings_data")
    fun saveSettings(newPerDay: Int, reviewPerDay: Int, easyDays: String): JSONObject =
        call("settings_save", newPerDay, reviewPerDay, easyDays)
    fun journey(): JSONObject = call("journey")
    fun questStart(mins: Int): JSONObject = call("quest_start", mins)
    fun questPause(): JSONObject = call("quest_pause")
    fun questComplete(): JSONObject = call("quest_complete")
    fun questReset(): JSONObject = call("quest_reset")
    fun insights(): JSONObject = call("insights")
    fun backups(): JSONObject = call("backups")
    fun backupCreate(): JSONObject = call("backup_create")
    fun backupRestore(path: String): JSONObject = call("backup_restore", path)
    fun backupDelete(path: String): JSONObject = call("backup_delete", path)
    fun exportState(): String = module!!.callAttr("export_state").toString()
    fun importState(text: String): JSONObject = call("import_state", text)
    fun syncGet(): JSONObject = call("sync_get")
    fun syncSave(configJson: String): JSONObject = call("sync_save", configJson)
    fun syncPlan(): JSONObject = call("sync_plan")
    fun syncDo(mode: String): JSONObject = call("sync_do", mode)
    fun trashList(): JSONObject = call("trash_list")
    fun trashRestore(tid: String): JSONObject = call("trash_restore", tid)
    fun trashPurge(tid: String): JSONObject = call("trash_purge", tid)
    fun trashClear(): JSONObject = call("trash_clear")
    fun start(deckId: String): JSONObject = call("start", deckId)
    fun reveal(): JSONObject = call("reveal")
    fun pick(index: Int): JSONObject = call("pick", index)
    fun submit(): JSONObject = call("submit")
    fun rate(rating: Int): JSONObject = call("rate", rating)
    fun restart(): JSONObject = call("restart")
}
