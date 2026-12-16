package app.voxcpm.studio.data

import okhttp3.mockwebserver.Dispatcher
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import okhttp3.mockwebserver.SocketPolicy
import okio.Buffer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.util.concurrent.atomic.AtomicInteger

/** How the app waits on a queued clip: status notes, and giving up when the server goes silent. */
class JobWaitTest {
    private val server = MockWebServer()

    @After fun stop() = server.shutdown()

    private fun req() = TtsRequest("hi", "", null, "", 2f, 10, 3)

    private fun wav(): Buffer {
        val pcm = ByteArray(200)
        val header = java.nio.ByteBuffer.allocate(44).order(java.nio.ByteOrder.LITTLE_ENDIAN)
            .put("RIFF".toByteArray()).putInt(36 + pcm.size).put("WAVEfmt ".toByteArray()).putInt(16)
            .putShort(1).putShort(1).putInt(24000).putInt(48000).putShort(2).putShort(16)
            .put("data".toByteArray()).putInt(pcm.size).array()
        return Buffer().write(header).write(pcm)
    }

    @Test fun reportsQueuedRunningThenDownloads() {
        val polls = AtomicInteger()
        val notes = mutableListOf<String?>()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse = when {
                request.method == "POST" -> MockResponse().setBody("""{"id":"j1","status":"queued"}""")
                request.path == "/jobs/j1/audio" -> MockResponse().setBody(wav()).addHeader("X-Seed", "3")
                else -> MockResponse().setBody(
                    when (polls.incrementAndGet()) {
                        1 -> """{"status":"queued","position":2}"""
                        2 -> """{"status":"running"}"""
                        else -> """{"status":"done"}"""
                    },
                )
            }
        }
        val api = VoxApi(server.url("/").toString(), "")
        val watcher = Thread { while (!Thread.currentThread().isInterrupted) { notes += api.statusNote; Thread.sleep(200) } }
        watcher.start()
        val result = api.synthesize(req(), File.createTempFile("vox", ".wav"))
        watcher.interrupt(); watcher.join()
        assertEquals(3, result.seed)
        assertTrue(notes.toString(), notes.any { it == "waiting in the server's queue (2 ahead)" })
        assertTrue(notes.toString(), notes.any { it == "server is generating" })
        assertEquals(null, api.statusNote)
    }

    @Test fun waitsWhileTheServerLoadsItsModel() {
        val submits = AtomicInteger()
        val notes = mutableListOf<String?>()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse = when {
                request.method == "POST" && submits.incrementAndGet() <= 2 ->
                    MockResponse().setResponseCode(503).setBody("""{"detail":"Still loading OmniVoice. Try again in a minute."}""")
                request.method == "POST" -> MockResponse().setBody("""{"id":"j3","status":"queued"}""")
                request.path == "/jobs/j3/audio" -> MockResponse().setBody(wav()).addHeader("X-Seed", "3")
                else -> MockResponse().setBody("""{"status":"done"}""")
            }
        }
        val api = VoxApi(server.url("/").toString(), "")
        val watcher = Thread { while (!Thread.currentThread().isInterrupted) { notes += api.statusNote; Thread.sleep(200) } }
        watcher.start()
        val result = api.synthesize(req(), File.createTempFile("vox", ".wav"))
        watcher.interrupt(); watcher.join()
        assertEquals(3, result.seed)
        assertEquals(3, submits.get())
        assertTrue(notes.toString(), notes.any { it?.startsWith("server is loading the model") == true })
    }

    @Test fun givesUpWhenTheServerStopsAnswering() {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse =
                if (request.method == "POST") MockResponse().setBody("""{"id":"j2","status":"queued"}""")
                else MockResponse().setSocketPolicy(SocketPolicy.NO_RESPONSE) // a stalled tunnel
        }
        val api = VoxApi(server.url("/").toString(), "")
        val started = System.currentTimeMillis()
        try {
            api.synthesize(req(), File.createTempFile("vox", ".wav"))
            throw AssertionError("expected to give up")
        } catch (e: VoxApiException) {
            val took = (System.currentTimeMillis() - started) / 1000
            println("gave up after ${took}s: ${e.message}")
            assertTrue(e.message!!.startsWith("Lost contact with the server"))
            assertTrue("took ${took}s", took in 175..260)
        }
    }
}
