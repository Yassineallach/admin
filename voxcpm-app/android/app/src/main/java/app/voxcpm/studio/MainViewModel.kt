package app.voxcpm.studio

import android.app.Application
import android.media.MediaPlayer
import android.net.Uri
import android.os.SystemClock
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import app.voxcpm.studio.audio.WavRecorder
import app.voxcpm.studio.data.EngineOptions
import app.voxcpm.studio.data.HistoryItem
import app.voxcpm.studio.data.ServerInfo
import app.voxcpm.studio.data.HistoryStore
import app.voxcpm.studio.data.InputStore
import app.voxcpm.studio.data.PendingBatch
import app.voxcpm.studio.data.PendingBatchStore
import app.voxcpm.studio.data.ReferenceStore
import app.voxcpm.studio.data.SavedInput
import app.voxcpm.studio.data.SavedVoice
import app.voxcpm.studio.data.VoiceStore
import app.voxcpm.studio.data.ZIP_ENTRY_OVERHEAD
import app.voxcpm.studio.data.planZipParts
import app.voxcpm.studio.data.Settings
import app.voxcpm.studio.data.TtsRequest
import app.voxcpm.studio.data.VoxApi
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.OutputStream
import java.util.UUID
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

enum class VoiceMode(val label: String, val key: String) {
    Default("Default", "default"),
    Design("Voice design", "design"),
    Clone("Voice clone", "clone"),
}

private fun ttsRequest(
    text: String, control: String, reference: File?, promptText: String,
    cfgValue: Float, timesteps: Int, seed: Int?, options: EngineOptions,
) = TtsRequest(
    text = text, control = control, referenceAudio = reference, promptText = promptText,
    cfgValue = cfgValue, inferenceTimesteps = timesteps, seed = seed,
    language = options.language, emoVector = options.emotionVector(),
    emoAlpha = if (options.emotion.isNotEmpty()) 1f else 0.6f, durationFactor = options.durationFactor,
    exaggeration = options.expressiveness,
)

/** Short texts still pay fixed overhead (network, model setup), so they count as at least this long. */
private const val MIN_COST_CHARS = 20

/** Generation time grows with the step count, though not fully linearly. */
private fun stepFactor(timesteps: Int) = 0.5f + 0.5f * timesteps / 10f

private fun clipCost(text: String, timesteps: Int) = maxOf(text.length, MIN_COST_CHARS) * stepFactor(timesteps)

private fun formatTime(seconds: Float): String {
    val s = seconds.toInt()
    return "%d:%02d".format(s / 60, s % 60)
}

class MainViewModel(app: Application) : AndroidViewModel(app) {
    private val settings = Settings(app)
    private val historyStore = HistoryStore(app)
    private val pendingStore = PendingBatchStore(app)
    private val referenceStore = ReferenceStore(app)
    private val voiceStore = VoiceStore(app)
    private val inputStore = InputStore(app)
    val historyDir: File get() = historyStore.dir

    // Generate form
    var text by mutableStateOf("")
    var mode by mutableStateOf(VoiceMode.Default)
    var voiceDescription by mutableStateOf("")
    var styleControl by mutableStateOf("")
    var promptText by mutableStateOf("")
    var cfgValue by mutableStateOf(2.0f)
    var timesteps by mutableStateOf(10)
    var seedText by mutableStateOf("")
    // IndexTTS-2.5 options
    var language by mutableStateOf("auto")
    /** One of [EngineOptions.EMOTIONS], or "" for none. */
    var emotion by mutableStateOf("")
    var emotionStrength by mutableStateOf(0.8f)
    var durationFactor by mutableStateOf(1f)
    var expressiveness by mutableStateOf(0.5f)

    /** What the connected server's model supports; the last known one until it is checked again. */
    var serverInfo by mutableStateOf(settings.serverInfo)
        private set

    // Reference audio for cloning
    var referenceFile by mutableStateOf<File?>(null)
        private set
    var referenceName by mutableStateOf<String?>(null)
        private set
    var isRecording by mutableStateOf(false)
        private set

    // Saved voices ("My voices")
    val voices = mutableStateListOf<SavedVoice>().apply { addAll(voiceStore.load()) }
    /** The saved voice currently used as the reference, null for an unsaved file or recording. */
    var selectedVoiceId by mutableStateOf<String?>(null)
        private set

    init {
        // Come back with the voice that was picked last time.
        voices.firstOrNull { it.id == settings.selectedVoiceId }?.let { voice ->
            selectedVoiceId = voice.id
            referenceFile = File(voice.referencePath)
            referenceName = voice.name
            promptText = voice.promptText
        }
        if (VoiceMode.Default.key !in serverInfo.modes) mode = VoiceMode.Clone
        // Quietly check which model the server runs, so the controls match it.
        if (settings.serverUrl.isNotBlank()) viewModelScope.launch { runCatching { refreshServerInfo() } }
    }
    private var recorder: WavRecorder? = null

    // Generation
    var isGenerating by mutableStateOf(false)
        private set
    var error by mutableStateOf<String?>(null)
    var status by mutableStateOf<String?>(null)
    /** Live "elapsed / time left" line while generating. */
    var progressText by mutableStateOf("")
        private set
    /** 0..1 once there is a time estimate, null while still estimating. */
    var progressFraction by mutableStateOf<Float?>(null)
        private set
    /** The text entered for each Generate press, by id, for grouping History by input. */
    val inputs = mutableStateMapOf<String, SavedInput>().apply { putAll(inputStore.load()) }
    /** "project" or "input". */
    var historyGroupBy by mutableStateOf(settings.historyGroupBy)
        private set

    fun groupHistoryBy(mode: String) {
        historyGroupBy = mode
        settings.historyGroupBy = mode
    }

    private fun persistInputs() {
        val snapshot = inputs.toMap()
        viewModelScope.launch(Dispatchers.IO) { inputStore.save(snapshot) }
    }

    // Projects: clips are grouped by project in History; new clips go into the current one.
    val projects = mutableStateListOf<String>()
    var currentProject by mutableStateOf("")
        private set

    /** When on, every non-empty line of [text] becomes its own clip. */
    var batchMode by mutableStateOf(false)
    /** Clips made by the most recent Generate press. */
    val lastBatch = mutableStateListOf<HistoryItem>()
    /** An unfinished run that can be resumed; survives restarts of the app. */
    var pendingBatch by mutableStateOf(pendingStore.load())
        private set
    /** The clip being regenerated, if any. */
    var regeneratingId by mutableStateOf<String?>(null)
        private set
    /** Outcome of the last regenerate, shown on that clip's card: (clip id, message, failed). */
    var regenerateResult by mutableStateOf<Triple<String, String, Boolean>?>(null)
        private set
    private var generateJob: Job? = null
    private var activeApi: VoxApi? = null

    // Settings
    var serverUrl by mutableStateOf(settings.serverUrl)
    var apiKey by mutableStateOf(settings.apiKey)
    var connectionStatus by mutableStateOf<String?>(null)
        private set

    // History & playback
    val history = mutableStateListOf<HistoryItem>().apply { addAll(historyStore.load()) }

    init {
        loadProjects()
    }
    var playingId by mutableStateOf<String?>(null)
        private set
    private var player: MediaPlayer? = null
    private var playQueue: List<HistoryItem> = emptyList()

    private fun api() = VoxApi(settings.serverUrl, settings.apiKey)

    /** Saves the server fields as they are typed or pasted, so Generate always uses what is shown. */
    fun persistSettings() {
        val newUrl = serverUrl.trim().trimEnd('/')
        if (newUrl != settings.serverUrl) {
            settings.secPerChar = 0f // different server, different speed
            connectionStatus = null
        }
        settings.serverUrl = serverUrl
        settings.apiKey = apiKey
    }

    fun saveSettings() {
        persistSettings()
        serverUrl = settings.serverUrl // show the cleaned-up address
    }

    fun testConnection() {
        saveSettings()
        connectionStatus = "Connecting…"
        viewModelScope.launch {
            connectionStatus = try {
                "Connected: " + refreshServerInfo().summary()
            } catch (e: Exception) {
                "Failed: ${e.message ?: e.javaClass.simpleName}"
            }
        }
    }

    /** Asks the server which model it runs and adapts the Generate page to it. */
    private suspend fun refreshServerInfo(): ServerInfo {
        val info = withContext(Dispatchers.IO) { api().health() }
        if (info.engine != serverInfo.engine) {
            settings.secPerChar = 0f // different model, different speed
            timesteps = info.stepsDefault
            cfgValue = info.cfgDefault
            info.expressiveness?.let { expressiveness = it[2] }
        }
        timesteps = timesteps.coerceIn(info.stepsMin, info.stepsMax)
        cfgValue = cfgValue.coerceIn(info.cfgMin, info.cfgMax)
        serverInfo = info
        settings.serverInfo = info
        if (VoiceMode.Default.key !in info.modes && mode != VoiceMode.Clone) mode = VoiceMode.Clone
        return info
    }

    /** Modes the connected model offers (IndexTTS-2.5 only clones). */
    fun modeAvailable(m: VoiceMode) = m.key in serverInfo.modes

    private fun currentOptions() = EngineOptions(
        engine = serverInfo.engine,
        language = if (serverInfo.languages.isNotEmpty()) language else "",
        emotion = if (serverInfo.emotionVector) emotion else "",
        emotionStrength = emotionStrength,
        durationFactor = if (serverInfo.duration) durationFactor else 1f,
        expressiveness = if (serverInfo.expressiveness != null) expressiveness else 0.5f,
    )

    fun setReferenceFromUri(uri: Uri) {
        val ctx = getApplication<Application>()
        viewModelScope.launch {
            try {
                val (file, name) = withContext(Dispatchers.IO) {
                    val displayName = ctx.contentResolver.query(uri, null, null, null, null)?.use { c ->
                        val i = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                        if (c.moveToFirst() && i >= 0) c.getString(i) else null
                    } ?: "reference audio"
                    val ext = displayName.substringAfterLast('.', "audio")
                    val dest = File(ctx.cacheDir, "reference_upload.$ext")
                    ctx.contentResolver.openInputStream(uri)!!.use { input ->
                        dest.outputStream().use { input.copyTo(it) }
                    }
                    dest to displayName
                }
                referenceFile = file
                referenceName = name
                leaveSavedVoice()
            } catch (e: Exception) {
                error = "Could not read audio: ${e.message}"
            }
        }
    }

    fun startRecording() {
        stopPlayback()
        val out = File(getApplication<Application>().cacheDir, "reference_recording.wav")
        try {
            recorder = WavRecorder(out).also { it.start() }
            isRecording = true
        } catch (e: Exception) {
            error = "Recording failed: ${e.message}"
        }
    }

    fun stopRecording() {
        val r = recorder ?: return
        recorder = null
        isRecording = false
        viewModelScope.launch {
            withContext(Dispatchers.IO) { r.stop() }
            referenceFile = File(getApplication<Application>().cacheDir, "reference_recording.wav")
            referenceName = "Microphone recording"
            leaveSavedVoice()
        }
    }

    fun clearReference() {
        selectVoice(null)
        referenceFile = null
        referenceName = null
        promptText = ""
    }

    /** The texts one Generate press will turn into clips. */
    fun pendingTexts(): List<String> =
        if (batchMode) text.lines().map { it.trim() }.filter { it.isNotEmpty() }
        else listOf(text.trim()).filter { it.isNotEmpty() }

    fun generate() {
        if (isGenerating) return
        val texts = pendingTexts()
        if (texts.isEmpty()) { error = "Enter some text first"; return }
        if (!modeAvailable(mode)) mode = VoiceMode.Clone
        val reference = if (mode == VoiceMode.Clone) referenceFile else null
        if (mode == VoiceMode.Clone && reference == null) {
            error = if (modeAvailable(VoiceMode.Default)) "Pick or record a reference voice first"
            else "${serverInfo.displayName} needs a voice to clone: pick a file, record one or choose from My voices"
            return
        }
        val control = when (mode) {
            VoiceMode.Default -> ""
            VoiceMode.Design -> voiceDescription.trim()
            VoiceMode.Clone -> styleControl.trim()
        }
        val inputId = UUID.randomUUID().toString()
        val batch = try {
            pendingStore.clear()
            PendingBatch(
                inputId = inputId,
                texts = texts, nextIndex = 0, doneIds = emptyList(),
                control = control, mode = mode.label,
                promptText = if (reference != null && serverInfo.transcript) promptText.trim() else "",
                cfgValue = cfgValue,
                // Steps only exist for VoxCPM; 10 keeps the time estimate neutral for other models.
                timesteps = if (serverInfo.steps) timesteps else 10,
                seed = seedText.trim().toIntOrNull(),
                referencePath = reference?.let { referenceStore.keep(it).absolutePath },
                options = currentOptions(),
                project = currentProject,
            )
        } catch (e: Exception) {
            error = "Could not prepare the reference audio: ${e.message}"; return
        }
        inputs[inputId] = SavedInput(text.trim(), System.currentTimeMillis())
        persistInputs()
        lastBatch.clear()
        run(batch)
    }

    /** Continues the saved run from the first clip that isn't finished yet. */
    fun resume() {
        val batch = pendingBatch ?: return
        if (isGenerating) return
        lastBatch.clear()
        lastBatch.addAll(batch.doneIds.mapNotNull { id -> history.firstOrNull { it.id == id } })
        run(batch)
    }

    fun discardPending() {
        if (isGenerating) return
        pendingStore.clear()
        pendingBatch = null
        cleanUpReferences()
    }

    private fun run(start: PendingBatch) {
        val texts = start.texts
        val base = ttsRequest(
            text = "", control = start.control, reference = start.referencePath?.let(::File),
            promptText = start.promptText, cfgValue = start.cfgValue, timesteps = start.timesteps,
            seed = start.seed, options = start.options,
        )
        val api = api().also { activeApi = it }
        stopPlayback()
        error = null
        status = null
        isGenerating = true
        pendingBatch = start
        val costs = texts.map { clipCost(it, start.timesteps) }
        generateJob = viewModelScope.launch {
            var batch = start
            var audioSec = 0f
            val batchStart = SystemClock.elapsedRealtime()
            var clipStart = batchStart
            var clipIndex = start.nextIndex

            fun refreshProgress() {
                val now = SystemClock.elapsedRealtime()
                val elapsed = (now - batchStart) / 1000f
                val prefix = if (texts.size > 1) "Clip ${clipIndex + 1} of ${texts.size} · " else ""
                val clipElapsed = (now - clipStart) / 1000f
                showProgress(prefix, elapsed) { rate ->
                    (rate * costs[clipIndex] - clipElapsed).coerceAtLeast(0f) + rate * costs.drop(clipIndex + 1).sum()
                }
            }

            withContext(Dispatchers.IO) { pendingStore.save(start) }
            val ticker = launch {
                while (true) {
                    refreshProgress()
                    delay(1000)
                }
            }
            try {
                for (i in start.nextIndex until texts.size) {
                    val clipText = texts[i]
                    clipIndex = i
                    clipStart = SystemClock.elapsedRealtime()
                    refreshProgress()
                    val id = UUID.randomUUID().toString()
                    val tmp = File(historyStore.dir, "$id.part")
                    val result = try {
                        withContext(Dispatchers.IO) {
                            api.synthesize(base.copy(text = clipText), tmp)
                                .also { tmp.renameTo(File(historyStore.dir, "$id.wav")) }
                        }
                    } catch (e: Exception) {
                        tmp.delete()
                        if (texts.size > 1 && e !is CancellationException) {
                            throw Exception("Clip ${i + 1} failed: ${e.message ?: e.javaClass.simpleName}", e)
                        }
                        throw e
                    }
                    learnSpeed((SystemClock.elapsedRealtime() - clipStart) / 1000f, costs[i])

                    val item = HistoryItem(
                        id = id, text = clipText, control = start.control, mode = start.mode,
                        seed = result.seed, durationSec = result.durationSec,
                        createdAt = System.currentTimeMillis(),
                        cfgValue = start.cfgValue, timesteps = start.timesteps,
                        promptText = start.promptText, referencePath = start.referencePath,
                        options = start.options, project = start.project,
                        inputId = start.inputId, inputLine = i,
                    )
                    history.add(0, item)
                    persistHistory()
                    lastBatch.add(item)
                    audioSec += result.durationSec ?: 0f
                    batch = batch.copy(nextIndex = i + 1, doneIds = batch.doneIds + id)
                    val saved = batch
                    withContext(Dispatchers.IO) { pendingStore.save(saved) }
                    pendingBatch = batch
                    if (texts.size == 1) {
                        status = buildString {
                            append("Done")
                            result.durationSec?.let { append(" · %.1fs audio".format(it)) }
                            append(" · took ${formatTime((SystemClock.elapsedRealtime() - batchStart) / 1000f)}")
                            result.seed?.let { append(" · seed $it") }
                        }
                        play(item)
                    }
                }
                withContext(Dispatchers.IO) { pendingStore.clear() }
                pendingBatch = null
                val took = formatTime((SystemClock.elapsedRealtime() - batchStart) / 1000f)
                if (texts.size > 1) {
                    status = if (start.nextIndex > 0) "Done · all ${texts.size} clips · took $took"
                    else "Done · ${texts.size} clips · %.1fs audio · took $took".format(audioSec)
                }
            } catch (e: Exception) {
                val made = "${batch.nextIndex} of ${texts.size} clips made"
                if (e is CancellationException || generateJob?.isCancelled == true) {
                    status = if (texts.size > 1) "Stopped · $made" else "Stopped"
                } else {
                    status = if (texts.size > 1 && batch.nextIndex > 0) made else null
                    error = e.message ?: e.javaClass.simpleName
                }
            } finally {
                ticker.cancel()
                isGenerating = false
                activeApi = null
            }
        }
    }

    /** Sets the live progress line; [timeLeft] maps the learned seconds-per-char rate to seconds left. */
    private fun showProgress(prefix: String, elapsed: Float, timeLeft: (Float) -> Float) {
        val rate = settings.secPerChar
        if (rate <= 0f) {
            progressFraction = null
            progressText = "$prefix${formatTime(elapsed)} elapsed · estimating time…" + serverNote()
            return
        }
        val left = timeLeft(rate)
        progressFraction = (elapsed / (elapsed + left)).coerceIn(0f, 0.99f)
        progressText = "$prefix${formatTime(elapsed)} elapsed · " +
            (if (left < 1f) "almost done…" else "about ${formatTime(left)} left") + serverNote()
    }

    /** What the server says about the clip in progress, e.g. "\nServer is generating". */
    private fun serverNote() = activeApi?.statusNote?.let { "\n" + it.replaceFirstChar(Char::uppercase) }.orEmpty()

    private fun learnSpeed(seconds: Float, cost: Float) {
        val measured = seconds / cost
        val old = settings.secPerChar
        settings.secPerChar = if (old <= 0f) measured else old * 0.6f + measured * 0.4f
    }

    /**
     * Makes [item] again with its original voice settings and [newText], replacing the old audio
     * in place. A fresh random seed gives a different take; keeping the seed only makes sense
     * when the text was edited.
     */
    fun regenerate(item: HistoryItem, newText: String, newSeed: Boolean) {
        if (isGenerating) return
        val clipText = newText.trim()
        if (clipText.isEmpty()) {
            regenerateResult = Triple(item.id, "The text is empty", true); return
        }
        var reference = item.referencePath?.let(::File)?.takeIf { it.exists() }
        if (item.mode == VoiceMode.Clone.label && reference == null) {
            // Clips made before version 1.4 didn't keep their reference voice.
            reference = referenceFile ?: run {
                regenerateResult = Triple(
                    item.id, "This clip's reference voice wasn't saved. Pick or record one on the Generate page first.", true,
                )
                return
            }
        }
        val request = ttsRequest(
            text = clipText, control = item.control, reference = reference,
            promptText = item.promptText, cfgValue = item.cfgValue, timesteps = item.timesteps,
            seed = if (newSeed) null else item.seed, options = item.options,
        )
        val cost = clipCost(clipText, item.timesteps)
        val api = api().also { activeApi = it }
        stopPlayback()
        error = null
        status = null
        regenerateResult = null
        isGenerating = true
        regeneratingId = item.id
        generateJob = viewModelScope.launch {
            val started = SystemClock.elapsedRealtime()
            val ticker = launch {
                while (true) {
                    val elapsed = (SystemClock.elapsedRealtime() - started) / 1000f
                    showProgress("Regenerating · ", elapsed) { rate -> (rate * cost - elapsed).coerceAtLeast(0f) }
                    delay(1000)
                }
            }
            val tmp = File(historyStore.dir, "${item.id}.part")
            try {
                val result = withContext(Dispatchers.IO) {
                    api.synthesize(request, tmp).also { tmp.renameTo(item.file(historyStore.dir)) }
                }
                val took = (SystemClock.elapsedRealtime() - started) / 1000f
                learnSpeed(took, cost)
                val keptReference = reference?.let { ref ->
                    if (ref.absolutePath == item.referencePath) ref.absolutePath
                    else withContext(Dispatchers.IO) { referenceStore.keep(ref).absolutePath }
                }
                val updated = item.copy(
                    text = clipText, seed = result.seed, durationSec = result.durationSec,
                    createdAt = System.currentTimeMillis(), referencePath = keptReference,
                    options = item.options.copy(engine = serverInfo.engine),
                )
                history.indexOfFirst { it.id == item.id }.takeIf { it >= 0 }?.let { history[it] = updated }
                lastBatch.indexOfFirst { it.id == item.id }.takeIf { it >= 0 }?.let { lastBatch[it] = updated }
                persistHistory()
                regenerateResult = Triple(item.id, "Regenerated · took ${formatTime(took)}", false)
                play(updated)
            } catch (e: Exception) {
                tmp.delete()
                regenerateResult = if (e is CancellationException || generateJob?.isCancelled == true) {
                    Triple(item.id, "Stopped · the old version was kept", false)
                } else {
                    Triple(item.id, "Regenerate failed: ${e.message ?: e.javaClass.simpleName}", true)
                }
            } finally {
                ticker.cancel()
                isGenerating = false
                regeneratingId = null
                activeApi = null
            }
        }
    }

    private fun cleanUpReferences() {
        val used = history.mapNotNull { it.referencePath }.toSet() +
            listOfNotNull(pendingBatch?.referencePath) + voices.map { it.referencePath }
        viewModelScope.launch(Dispatchers.IO) { referenceStore.deleteUnused(used) }
    }

    /** Uses a saved voice as the clone reference, or with null just forgets the selection. */
    fun selectVoice(voice: SavedVoice?) {
        selectedVoiceId = voice?.id
        settings.selectedVoiceId = voice?.id
        if (voice != null) {
            referenceFile = File(voice.referencePath)
            referenceName = voice.name
            promptText = voice.promptText
        }
    }

    /** Switching from a saved voice to a new clip: the saved voice's transcript doesn't belong to it. */
    private fun leaveSavedVoice() {
        if (selectedVoiceId != null) promptText = ""
        selectVoice(null)
    }

    /** Saves the current reference clip and transcript as a named voice and selects it. */
    fun saveCurrentVoice(name: String) {
        val source = referenceFile ?: return
        val voiceName = name.trim().ifEmpty { "Voice ${voices.size + 1}" }
        val transcript = promptText.trim()
        viewModelScope.launch {
            try {
                val kept = withContext(Dispatchers.IO) { referenceStore.keep(source) }
                val voice = SavedVoice(
                    id = UUID.randomUUID().toString(), name = voiceName,
                    referencePath = kept.absolutePath, promptText = transcript,
                    createdAt = System.currentTimeMillis(),
                )
                voices.add(voice)
                persistVoices()
                selectVoice(voice)
            } catch (e: Exception) {
                error = "Could not save the voice: ${e.message}"
            }
        }
    }

    fun renameVoice(voice: SavedVoice, name: String) {
        val i = voices.indexOfFirst { it.id == voice.id }.takeIf { it >= 0 } ?: return
        val updated = voice.copy(name = name.trim().ifEmpty { voice.name })
        voices[i] = updated
        if (selectedVoiceId == voice.id) referenceName = updated.name
        persistVoices()
    }

    /** Keeps the selected voice's transcript in sync when it's edited on the Generate page. */
    fun updateSelectedVoiceTranscript() {
        val id = selectedVoiceId ?: return
        val i = voices.indexOfFirst { it.id == id }.takeIf { it >= 0 } ?: return
        voices[i] = voices[i].copy(promptText = promptText.trim())
        persistVoices()
    }

    fun deleteVoice(voice: SavedVoice) {
        if (playingId == voicePlayId(voice)) stopPlayback()
        voices.removeAll { it.id == voice.id }
        if (selectedVoiceId == voice.id) clearReference()
        persistVoices()
        cleanUpReferences()
    }

    fun voicePlayId(voice: SavedVoice) = "voice:${voice.id}"

    /** Plays a saved voice's reference clip. */
    fun toggleVoicePreview(voice: SavedVoice) {
        val id = voicePlayId(voice)
        if (playingId == id) { stopPlayback(); return }
        stopPlayback()
        try {
            player = MediaPlayer().apply {
                setDataSource(voice.referencePath)
                setOnCompletionListener { stopPlayback() }
                prepare()
                start()
            }
            playingId = id
        } catch (e: Exception) {
            error = "Playback failed: ${e.message}"
        }
    }

    private fun persistVoices() {
        val snapshot = voices.toList()
        viewModelScope.launch(Dispatchers.IO) { voiceStore.save(snapshot) }
    }

    /** Projects that exist, in creation order, from the saved list and the clips' own projects. */
    private fun loadProjects() {
        val names = (settings.projects + history.map { it.project }.reversed()).filter { it.isNotBlank() }.distinct()
        projects.clear()
        projects.addAll(names)
        currentProject = settings.currentProject.takeIf { it.isEmpty() || it in names } ?: ""
    }

    fun selectProject(name: String) {
        currentProject = name
        settings.currentProject = name
    }

    /** Creates a project (or picks it if it already exists) and makes it the current one. */
    fun createProject(name: String) {
        val clean = name.trim().take(40)
        if (clean.isEmpty()) return
        if (clean !in projects) {
            projects.add(clean)
            settings.projects = projects.toList()
        }
        selectProject(clean)
    }

    fun renameProject(old: String, new: String) {
        val clean = new.trim().take(40)
        if (old.isEmpty() || clean.isEmpty() || clean == old) return
        updateClips({ it.project == old }) { it.copy(project = clean) }
        val i = projects.indexOf(old)
        if (clean in projects) projects.remove(old) else if (i >= 0) projects[i] = clean
        settings.projects = projects.toList()
        if (currentProject == old) selectProject(clean)
    }

    /** Removes a project; its clips are kept and become Unsorted. */
    fun deleteProject(name: String) {
        updateClips({ it.project == name }) { it.copy(project = "") }
        projects.remove(name)
        settings.projects = projects.toList()
        if (currentProject == name) selectProject("")
    }

    fun moveToProject(item: HistoryItem, project: String) {
        updateClips({ it.id == item.id }) { it.copy(project = project) }
    }

    private fun updateClips(which: (HistoryItem) -> Boolean, change: (HistoryItem) -> HistoryItem) {
        history.indices.filter { which(history[it]) }.forEach { history[it] = change(history[it]) }
        lastBatch.indices.filter { which(lastBatch[it]) }.forEach { lastBatch[it] = change(lastBatch[it]) }
        persistHistory()
    }

    fun engineName(engine: String) = when (engine) {
        "indextts" -> "IndexTTS-2.5"
        "omnivoice" -> "OmniVoice"
        "chatterbox" -> "Chatterbox"
        else -> "VoxCPM2"
    }

    fun cancelGeneration() {
        generateJob?.cancel()
        activeApi?.cancel()
    }

    fun reuse(item: HistoryItem) {
        text = item.text
        seedText = item.seed?.toString().orEmpty()
        item.options.let { o ->
            if (o.language.isNotEmpty()) language = o.language
            emotion = o.emotion
            emotionStrength = o.emotionStrength
            durationFactor = o.durationFactor
            expressiveness = o.expressiveness
        }
        when (item.mode) {
            VoiceMode.Design.label -> { mode = VoiceMode.Design; voiceDescription = item.control }
            VoiceMode.Clone.label -> { mode = VoiceMode.Clone; styleControl = item.control }
            else -> mode = VoiceMode.Default
        }
    }

    fun togglePlay(item: HistoryItem) {
        if (playingId == item.id) stopPlayback() else play(item)
    }

    /** Plays the clips one after another. */
    fun playAll(items: List<HistoryItem>) {
        if (items.isEmpty()) return
        play(items.first(), queue = items.drop(1))
    }

    private fun play(item: HistoryItem, queue: List<HistoryItem> = emptyList()) {
        stopPlayback()
        playQueue = queue
        try {
            player = MediaPlayer().apply {
                setDataSource(item.file(historyStore.dir).absolutePath)
                setOnCompletionListener {
                    val rest = playQueue
                    if (rest.isNotEmpty()) play(rest.first(), rest.drop(1)) else stopPlayback()
                }
                prepare()
                start()
            }
            playingId = item.id
        } catch (e: Exception) {
            error = "Playback failed: ${e.message}"
        }
    }

    fun stopPlayback() {
        player?.release()
        player = null
        playingId = null
        playQueue = emptyList()
    }

    fun delete(item: HistoryItem) {
        if (playingId == item.id) stopPlayback()
        item.file(historyStore.dir).delete()
        history.remove(item)
        lastBatch.remove(item)
        persistHistory()
        cleanUpReferences()
        if (item.inputId.isNotEmpty() && history.none { it.inputId == item.inputId }) {
            inputs.remove(item.inputId)
            persistInputs()
        }
    }

    fun exportTo(item: HistoryItem, uri: Uri) {
        val ctx = getApplication<Application>()
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) {
                    ctx.contentResolver.openOutputStream(uri)!!.use { out ->
                        item.file(historyStore.dir).inputStream().use { it.copyTo(out) }
                    }
                }
                status = "Saved"
            } catch (e: Exception) {
                error = "Save failed: ${e.message}"
            }
        }
    }

    /**
     * Writes [items] into one zip at [uri] in the given order: audio as 1.wav, 2.wav, … and/or
     * each clip's text as 1.txt, 2.txt, … Returns a message for the user.
     */
    suspend fun exportZip(items: List<HistoryItem>, uri: Uri, audio: Boolean, texts: Boolean): String {
        val ctx = getApplication<Application>()
        return try {
            withContext(Dispatchers.IO) {
                ctx.contentResolver.openOutputStream(uri)!!.use { writeZip(it, items, 1, audio, texts) }
            }
            "Saved ${items.size} ${zipContents(audio, texts)} to ZIP"
        } catch (e: Exception) {
            "ZIP failed: ${e.message ?: e.javaClass.simpleName}"
        }
    }

    /** Roughly how big the ZIP of [items] will be, in bytes. */
    fun zipSize(items: List<HistoryItem>, audio: Boolean, texts: Boolean) = zipEntrySizes(items, audio, texts).sum()

    /**
     * Saves [items] as several ZIPs in the folder [treeUri], each under [ZIP_PART_LIMIT]: base_part1of3.zip, …
     * Numbering continues across parts (part 2 starts where part 1 ended).
     */
    suspend fun exportZipParts(
        items: List<HistoryItem>, treeUri: Uri, audio: Boolean, texts: Boolean, baseName: String,
    ): String {
        val resolver = getApplication<Application>().contentResolver
        return try {
            val parts = planZipParts(zipEntrySizes(items, audio, texts))
            withContext(Dispatchers.IO) {
                val folder = DocumentsContract.buildDocumentUriUsingTree(
                    treeUri, DocumentsContract.getTreeDocumentId(treeUri),
                )
                parts.forEachIndexed { p, range ->
                    val name = "${baseName}_part${p + 1}of${parts.size}.zip"
                    val doc = DocumentsContract.createDocument(resolver, folder, "application/zip", name)
                        ?: error("could not create $name")
                    resolver.openOutputStream(doc)!!.use {
                        writeZip(it, items.subList(range.first, range.last + 1), range.first + 1, audio, texts)
                    }
                }
            }
            "Saved ${items.size} ${zipContents(audio, texts)} in ${parts.size} ZIPs, each under 20 MB"
        } catch (e: Exception) {
            "ZIP failed: ${e.message ?: e.javaClass.simpleName}"
        }
    }

    private fun zipContents(audio: Boolean, texts: Boolean) = when {
        audio && texts -> "clips and texts"
        texts -> "texts"
        else -> "clips"
    }

    private fun zipEntrySizes(items: List<HistoryItem>, audio: Boolean, texts: Boolean) = items.map { item ->
        (if (audio) item.file(historyStore.dir).length() + ZIP_ENTRY_OVERHEAD else 0L) +
            (if (texts) item.text.toByteArray(Charsets.UTF_8).size + ZIP_ENTRY_OVERHEAD else 0L)
    }

    /** Writes [items] as firstNumber.wav / firstNumber.txt, firstNumber+1…, into one ZIP. */
    private fun writeZip(out: OutputStream, items: List<HistoryItem>, firstNumber: Int, audio: Boolean, texts: Boolean) {
        ZipOutputStream(out.buffered()).use { zip ->
            items.forEachIndexed { i, item ->
                val number = firstNumber + i
                if (audio) {
                    zip.putNextEntry(ZipEntry("$number.wav"))
                    item.file(historyStore.dir).inputStream().use { it.copyTo(zip) }
                    zip.closeEntry()
                }
                if (texts) {
                    zip.putNextEntry(ZipEntry("$number.txt"))
                    zip.write(item.text.toByteArray(Charsets.UTF_8))
                    zip.closeEntry()
                }
            }
        }
    }

    private fun persistHistory() {
        val snapshot = history.toList()
        viewModelScope.launch(Dispatchers.IO) { historyStore.save(snapshot) }
    }

    override fun onCleared() {
        cancelGeneration()
        recorder?.stop()
        stopPlayback()
    }
}
