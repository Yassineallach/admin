package app.voxcpm.studio.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

class Settings(context: Context) {
    private val prefs = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    var serverUrl: String
        get() = prefs.getString("server_url", "") ?: ""
        set(value) = prefs.edit().putString("server_url", value.trim().trimEnd('/')).apply()

    var apiKey: String
        get() = prefs.getString("api_key", "") ?: ""
        set(value) = prefs.edit().putString("api_key", value.trim()).apply()

    /** Project new clips go into; "" means Unsorted. */
    var currentProject: String
        get() = prefs.getString("current_project", "") ?: ""
        set(value) = prefs.edit().putString("current_project", value).apply()

    /** Project names in the order they were created, including ones without clips yet. */
    var projects: List<String>
        get() = runCatching {
            val a = JSONArray(prefs.getString("projects", "[]"))
            (0 until a.length()).map { a.getString(it) }
        }.getOrDefault(emptyList())
        set(value) = prefs.edit().putString("projects", JSONArray(value).toString()).apply()

    /** How History groups clips: "project" or "input". */
    var historyGroupBy: String
        get() = prefs.getString("history_group_by", "project") ?: "project"
        set(value) = prefs.edit().putString("history_group_by", value).apply()

    /** The saved voice picked last time in Voice clone mode. */
    var selectedVoiceId: String?
        get() = prefs.getString("selected_voice", null)
        set(value) = prefs.edit().putString("selected_voice", value).apply()

    /** Capabilities of the server last connected to, so the UI fits it before the next check. */
    var serverInfo: ServerInfo
        get() = prefs.getString("server_info", null)
            ?.let { runCatching { ServerInfo.fromJson(JSONObject(it)) }.getOrNull() } ?: ServerInfo.VOXCPM
        set(value) = prefs.edit().putString("server_info", value.toJson().toString()).apply()

    /** Learned generation speed of the server, used for time estimates. 0 = not measured yet. */
    var secPerChar: Float
        get() = prefs.getFloat("sec_per_char", 0f)
        set(value) = prefs.edit().putFloat("sec_per_char", value).apply()
}
