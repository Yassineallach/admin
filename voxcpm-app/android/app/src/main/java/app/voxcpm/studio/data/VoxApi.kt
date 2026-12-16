package app.voxcpm.studio.data

import okhttp3.Call
import okhttp3.Dns
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.Response
import okhttp3.dnsoverhttps.DnsOverHttps
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.InetAddress
import java.net.UnknownHostException
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

private const val POLL_MS = 2000L
/** How long to wait for a server that is still loading its model, and how often to ask. */
private const val MAX_LOADING_WAIT_MS = 15 * 60_000L
private const val LOADING_POLL_MS = 5000L
/** How long to keep checking on a clip without any answer before giving up on the connection. */
private const val MAX_SILENCE_MS = 3 * 60_000L

data class TtsRequest(
    val text: String,
    val control: String,
    val referenceAudio: File?,
    val promptText: String,
    val cfgValue: Float,
    val inferenceTimesteps: Int,
    val seed: Int?,
    // IndexTTS-2.5 only; VoxCPM servers ignore them.
    val language: String = "",
    /** 8 values in [ServerInfo.emotions] order, or null for no emotion. */
    val emoVector: List<Float>? = null,
    val emoAlpha: Float = 1f,
    val durationFactor: Float = 1f,
    /** Chatterbox only. */
    val exaggeration: Float = 0.5f,
)

data class TtsResult(val seed: Int?, val durationSec: Float?, val generationSec: Float?)

class VoxApiException(message: String) : IOException(message)

/** Every *.trycloudflare.com quick tunnel is served from these Cloudflare addresses. */
internal val TRYCLOUDFLARE_IPS = listOf("104.16.230.132", "104.16.231.132")

private fun dohResolver(url: String, vararg bootstrap: String): Dns = DnsOverHttps.Builder()
    .client(OkHttpClient())
    .url(url.toHttpUrl())
    .bootstrapDnsHosts(bootstrap.map { InetAddress.getByName(it) })
    .build()

/**
 * Finds a server's address even when the phone's DNS can't: a new trycloudflare.com name can be
 * cached as "not found" if looked up too early, and some networks, Private DNS or ad-blocking
 * settings don't resolve these names at all. Tries each resolver in turn; for trycloudflare.com
 * it finally uses Cloudflare's fixed tunnel addresses, which needs no lookup at all.
 */
internal class FallbackDns(private val resolvers: List<Dns>) : Dns {
    override fun lookup(hostname: String): List<InetAddress> {
        var firstError: UnknownHostException? = null
        for (resolver in resolvers) {
            try {
                val found = resolver.lookup(hostname)
                if (found.isNotEmpty()) return found
            } catch (e: Exception) {
                if (firstError == null) firstError = e as? UnknownHostException ?: UnknownHostException(hostname)
            }
        }
        if (hostname.endsWith(".trycloudflare.com")) {
            return TRYCLOUDFLARE_IPS.map { InetAddress.getByAddress(hostname, InetAddress.getByName(it).address) }
        }
        throw firstError ?: UnknownHostException(hostname)
    }

    companion object {
        val DEFAULT by lazy {
            FallbackDns(
                listOf(
                    Dns.SYSTEM,
                    dohResolver("https://cloudflare-dns.com/dns-query", "1.1.1.1", "1.0.0.1"),
                    dohResolver("https://dns.google/dns-query", "8.8.8.8", "8.8.4.4"),
                ),
            )
        }
    }
}

/** Client for voxcpm-app/server/server.py. */
class VoxApi(private val baseUrl: String, private val apiKey: String) {

    private val client = OkHttpClient.Builder()
        .dns(FallbackDns.DEFAULT)
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.MINUTES) // a long text on a CPU-only server can take many minutes
        .writeTimeout(2, TimeUnit.MINUTES)
        .build()

    @Volatile private var currentCall: Call? = null

    /** Short timeouts for the quick status checks: a stalled tunnel must not hang one for long. */
    private val pollClient by lazy {
        client.newBuilder().readTimeout(20, TimeUnit.SECONDS).callTimeout(30, TimeUnit.SECONDS).build()
    }

    /** What the server last said about the clip in progress, for the progress line. */
    @Volatile var statusNote: String? = null
        private set

    @Volatile private var cancelled = false
    @Volatile private var currentJob: String? = null
    /** Whether the server has the /jobs API; null until the first clip finds out. */
    @Volatile private var jobsSupported: Boolean? = null

    /** Aborts the clip in progress, also dropping it from the server's queue. */
    fun cancel() {
        cancelled = true
        currentCall?.cancel()
        currentJob?.let { job ->
            thread(name = "cancel-job") {
                runCatching {
                    client.newCall(Request.Builder().url(url("/jobs/$job")).auth().delete().build()).execute().close()
                }
            }
        }
    }

    private fun Request.Builder.auth(): Request.Builder {
        // ngrok's free plan can put a warning page in front of the server; this header skips it.
        header("ngrok-skip-browser-warning", "1")
        return if (apiKey.isNotEmpty()) header("Authorization", "Bearer $apiKey") else this
    }

    private fun url(path: String): String {
        if (baseUrl.isBlank()) throw VoxApiException("Set the server URL in Settings first")
        val base = if (baseUrl.startsWith("http://") || baseUrl.startsWith("https://")) baseUrl else "http://$baseUrl"
        return base.trimEnd('/') + path
    }

    fun health(): ServerInfo = explainGoneHost {
        val request = Request.Builder().url(url("/health")).auth().get().build()
        client.newCall(request).execute().use { response ->
            ensureOk(response)
            ServerInfo.fromJson(JSONObject(response.body!!.string()))
        }
    }

    /**
     * A trycloudflare.com address only exists while its notebook runs: once Colab or Kaggle stops
     * the session, the name stops resolving. Say that instead of "Unable to resolve host".
     */
    private fun <T> explainGoneHost(block: () -> T): T = try {
        block()
    } catch (e: UnknownHostException) {
        throw VoxApiException(
            if (baseUrl.contains("trycloudflare.com")) {
                "Can't find $baseUrl. Check that Settings has the address from the notebook you are running " +
                    "now (each run makes a new one). If the session stopped, start it again and paste its new address."
            } else {
                "Can't find the server ${e.message.orEmpty()}. Check the address in Settings and your internet."
            },
        )
    }

    /**
     * Generates speech and writes the wav to [output].
     *
     * Uses the server's job queue when it has one: the request returns at once and the app polls
     * until the audio is ready, so tunnels that cut long requests (Cloudflare: ~100 s, error 524)
     * can't break slow generations. Older servers fall back to a single /tts request.
     */
    fun synthesize(req: TtsRequest, output: File): TtsResult = explainGoneHost {
        if (jobsSupported != false) {
            val job = submitJob(req)
            if (job != null) {
                jobsSupported = true
                return@explainGoneHost awaitJob(job, output)
            }
            jobsSupported = false
        }
        synthesizeDirect(req, output)
    }

    private fun formBody(req: TtsRequest): MultipartBody {
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("text", req.text)
            .addFormDataPart("control", req.control)
            .addFormDataPart("prompt_text", req.promptText)
            .addFormDataPart("cfg_value", req.cfgValue.toString())
            .addFormDataPart("inference_timesteps", req.inferenceTimesteps.toString())
        req.seed?.let { body.addFormDataPart("seed", it.toString()) }
        if (req.language.isNotEmpty()) body.addFormDataPart("language", req.language)
        req.emoVector?.let { body.addFormDataPart("emo_vector", it.joinToString(",")) }
        body.addFormDataPart("emo_alpha", req.emoAlpha.toString())
        body.addFormDataPart("duration_factor", req.durationFactor.toString())
        body.addFormDataPart("exaggeration", req.exaggeration.toString())
        req.referenceAudio?.let {
            body.addFormDataPart(
                "reference_audio", it.name,
                it.asRequestBody("application/octet-stream".toMediaType()),
            )
        }
        return body.build()
    }

    private fun execute(request: Request, using: OkHttpClient = client): Response {
        if (cancelled) throw IOException("Canceled")
        return using.newCall(request).also { currentCall = it }.execute()
    }

    /** Queues the clip; returns its job id, or null when the server is too old to have /jobs. */
    private fun submitJob(req: TtsRequest): String? {
        val started = System.currentTimeMillis()
        while (true) {
            val request = Request.Builder().url(url("/jobs")).auth().post(formBody(req)).build()
            execute(request).use { response ->
                if (response.code == 404 || response.code == 405) return null
                // A server that just started (e.g. Modal after a break) answers 503 while its model loads.
                val loading = response.code == 503 && response.peekBody(2000).string().contains("Still loading")
                if (!loading) {
                    ensureOk(response)
                    statusNote = null
                    return JSONObject(response.body!!.string()).getString("id").also { currentJob = it }
                }
            }
            val waitedMs = System.currentTimeMillis() - started
            if (waitedMs > MAX_LOADING_WAIT_MS) {
                throw VoxApiException("The server is still loading its model after 15 minutes. Check the server.")
            }
            statusNote = "server is loading the model (${waitedMs / 1000}s; a first start can take a few minutes)"
            try {
                Thread.sleep(LOADING_POLL_MS)
            } catch (e: InterruptedException) {
                throw IOException("Canceled")
            }
        }
    }

    private fun awaitJob(job: String, output: File): TtsResult {
        var lastAnswer = System.currentTimeMillis()
        statusNote = "sent to the server"
        try {
            while (true) {
                Thread.sleep(POLL_MS)
                val status = try {
                    execute(Request.Builder().url(url("/jobs/$job")).auth().get().build(), pollClient).use { response ->
                        if (response.code == 404) {
                            throw VoxApiException("The server lost this clip (was it restarted?). Try again.")
                        }
                        // Tunnels answer 5xx while they reconnect; treat it like a dropped connection.
                        if (response.code >= 500) throw IOException("Server unavailable (${response.code})")
                        ensureOk(response)
                        JSONObject(response.body!!.string())
                    }
                } catch (e: VoxApiException) {
                    throw e
                } catch (e: IOException) {
                    // Mobile data or the tunnel drops for a moment: keep waiting, the server is still working.
                    if (cancelled) throw e
                    val silentMs = System.currentTimeMillis() - lastAnswer
                    if (silentMs > MAX_SILENCE_MS) {
                        throw VoxApiException(
                            "Lost contact with the server for 3 minutes. Its tunnel has probably dropped: run the " +
                                "notebook's last cell again, paste the new address in Settings, then press Resume.",
                        )
                    }
                    statusNote = "no answer from the server for ${silentMs / 1000}s"
                    continue
                }
                lastAnswer = System.currentTimeMillis()
                statusNote = when (status.optString("status")) {
                    "queued" -> "waiting in the server's queue" +
                        status.optInt("position").takeIf { it > 0 }?.let { " ($it ahead)" }.orEmpty()
                    "running" -> "server is generating"
                    else -> statusNote
                }
                when (status.optString("status")) {
                    "done" -> return downloadJob(job, output)
                    "error" -> throw VoxApiException(status.optString("error").ifBlank { "Generation failed" })
                    "cancelled" -> throw IOException("Canceled")
                }
            }
        } catch (e: InterruptedException) {
            throw IOException("Canceled")
        } finally {
            currentJob = null
            statusNote = null
        }
    }

    private fun downloadJob(job: String, output: File): TtsResult {
        var attempt = 0
        while (true) {
            try {
                statusNote = "downloading the audio"
                return execute(Request.Builder().url(url("/jobs/$job/audio")).auth().get().build(), pollClient)
                    .use { readAudio(it, output) }
            } catch (e: VoxApiException) {
                throw e
            } catch (e: IOException) {
                if (cancelled || ++attempt >= 3) throw e
                Thread.sleep(POLL_MS)
            }
        }
    }

    private fun synthesizeDirect(req: TtsRequest, output: File): TtsResult {
        val request = Request.Builder().url(url("/tts")).auth().post(formBody(req)).build()
        return execute(request).use { readAudio(it, output) }
    }

    private fun readAudio(response: Response, output: File): TtsResult {
        ensureOk(response)
        output.parentFile?.mkdirs()
        response.body!!.byteStream().use { input ->
            output.outputStream().use { input.copyTo(it) }
        }
        return TtsResult(
            seed = response.header("X-Seed")?.toIntOrNull()?.takeIf { it >= 0 },
            durationSec = response.header("X-Duration")?.toFloatOrNull(),
            generationSec = response.header("X-Generation-Seconds")?.toFloatOrNull(),
        )
    }

    private fun ensureOk(response: Response) {
        if (response.isSuccessful) return
        if (response.code == 502 || response.code == 530) {
            throw VoxApiException(
                "The tunnel can't reach the server (error ${response.code}): it is still starting, or it stopped. " +
                    "Check the notebook — the server cell says when the model is ready, and the Troubleshooting " +
                    "cell shows the server's log.",
            )
        }
        if (response.code == 503) {
            throw VoxApiException(
                runCatching { JSONObject(response.body!!.string()).optString("detail") }.getOrNull()
                    ?.takeIf { it.isNotBlank() } ?: "The server is still loading the model. Try again in a minute.",
            )
        }
        if (response.code == 524) {
            throw VoxApiException(
                "The tunnel timed out after 100 s (error 524). Restart the server notebook so it uses the " +
                    "latest server.py, which avoids this.",
            )
        }
        val raw = response.body?.string().orEmpty()
        val detail = runCatching { JSONObject(raw).optString("detail") }.getOrNull()
            ?.takeIf { it.isNotBlank() } ?: raw.take(300).ifBlank { response.message }
        throw VoxApiException("Server error ${response.code}: $detail")
    }
}
