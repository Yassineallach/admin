package app.voxcpm.studio.data

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test

class ProjectJsonTest {
    @Test fun clipKeepsItsProject() {
        val item = HistoryItem("id1", "hello", "", "Voice clone", 3, 1.5f, 42L, project = "Podcast ep. 1")
        assertEquals("Podcast ep. 1", HistoryItem.fromJson(JSONObject(item.toJson().toString())).project)
    }

    @Test fun clipKeepsItsInputAndLine() {
        val item = HistoryItem("id2", "line two", "", "Default", null, null, 1L, inputId = "in-1", inputLine = 1)
        val back = HistoryItem.fromJson(JSONObject(item.toJson().toString()))
        assertEquals("in-1" to 1, back.inputId to back.inputLine)
        val batch = PendingBatch(listOf("a"), 0, emptyList(), "", "Default", "", 2f, 10, null, null, inputId = "in-1")
        assertEquals("in-1", PendingBatch.fromJson(JSONObject(batch.toJson().toString())).inputId)
    }

    @Test fun clipsFromBeforeProjectsAreUnsorted() {
        val old = JSONObject("""{"id":"a","text":"t","control":"","mode":"Default","seed":null,"duration":null,"createdAt":1}""")
        assertEquals("", HistoryItem.fromJson(old).project)
        assertEquals("" to -1, HistoryItem.fromJson(old).let { it.inputId to it.inputLine })
    }

    @Test fun unfinishedRunKeepsItsProject() {
        val batch = PendingBatch(listOf("a", "b"), 1, listOf("x"), "", "Default", "", 2f, 10, null, null, project = "Audiobook")
        assertEquals("Audiobook", PendingBatch.fromJson(JSONObject(batch.toJson().toString())).project)
    }
}
