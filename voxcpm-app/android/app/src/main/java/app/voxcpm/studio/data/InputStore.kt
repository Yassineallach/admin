package app.voxcpm.studio.data

import android.content.Context
import org.json.JSONObject
import java.io.File

/** The full text entered for one Generate press, so History can group its clips under it. */
data class SavedInput(val text: String, val createdAt: Long)

/** Inputs by id, in files/inputs.json. */
class InputStore(context: Context) {
    private val file = File(context.filesDir, "inputs.json")

    fun load(): Map<String, SavedInput> = runCatching {
        val o = JSONObject(file.readText())
        o.keys().asSequence().associateWith { id ->
            o.getJSONObject(id).let { SavedInput(it.optString("text"), it.optLong("createdAt")) }
        }
    }.getOrDefault(emptyMap())

    fun save(inputs: Map<String, SavedInput>) {
        val o = JSONObject()
        inputs.forEach { (id, input) -> o.put(id, JSONObject().put("text", input.text).put("createdAt", input.createdAt)) }
        file.writeText(o.toString())
    }
}
