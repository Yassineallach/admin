package app.voxcpm.studio.data

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test

class ProjectJsonTest {
    @Test fun clipKeepsItsProject() {
        val item = HistoryItem("id1", "hello", "", "Voice clone", 3, 1.5f, 42L, project = "Podcast ep. 1")
        assertEquals("Podcast ep. 1", HistoryItem.fromJson(JSONObject(item.toJson().toString())).project)
    }

    @Test fun clipsFromBeforeProjectsAreUnsorted() {
        val old = JSONObject("""{"id":"a","text":"t","control":"","mode":"Default","seed":null,"duration":null,"createdAt":1}""")
        assertEquals("", HistoryItem.fromJson(old).project)
    }

    @Test fun unfinishedRunKeepsItsProject() {
        val batch = PendingBatch(listOf("a", "b"), 1, listOf("x"), "", "Default", "", 2f, 10, null, null, project = "Audiobook")
        assertEquals("Audiobook", PendingBatch.fromJson(JSONObject(batch.toJson().toString())).project)
    }
}
