package app.voxcpm.studio.ui

import android.content.Intent
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AudioFile
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.Download
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.FolderZip
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Notes
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.core.content.FileProvider
import app.voxcpm.studio.MainViewModel
import app.voxcpm.studio.data.EngineOptions
import app.voxcpm.studio.data.HistoryItem
import app.voxcpm.studio.data.ZIP_PART_LIMIT
import kotlinx.coroutines.launch
import java.text.DateFormat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun HistoryScreen(vm: MainViewModel, modifier: Modifier = Modifier, onReuse: (HistoryItem) -> Unit) {
    if (vm.history.isEmpty()) {
        Box(modifier.fillMaxSize().padding(24.dp), contentAlignment = Alignment.Center) {
            Text("Nothing generated yet.", style = MaterialTheme.typography.bodyLarge)
        }
        return
    }
    val collapsed = remember { mutableStateMapOf<String, Boolean>() }
    val groups = if (vm.historyGroupBy == "input") groupByInput(vm) else groupByProject(vm)
    LazyColumn(
        modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        item(key = "header") {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Group by", style = MaterialTheme.typography.titleSmall)
                    Spacer(Modifier.width(12.dp))
                    SingleChoiceSegmentedButtonRow {
                        listOf("project" to "Project", "input" to "Input text").forEachIndexed { i, (mode, label) ->
                            SegmentedButton(
                                selected = vm.historyGroupBy == mode,
                                onClick = { vm.groupHistoryBy(mode) },
                                shape = SegmentedButtonDefaults.itemShape(i, 2),
                            ) { Text(label) }
                        }
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        "${vm.history.size} clips in ${groups.size} " + if (groups.size == 1) "group" else "groups",
                        Modifier.weight(1f), style = MaterialTheme.typography.titleMedium,
                    )
                    // Oldest first, so the numbers follow the order the clips were made in.
                    DownloadAllButton(vm) { vm.history.reversed() }
                }
            }
        }
        groups.forEach { group ->
            val isCollapsed = collapsed[group.key] == true
            item(key = "group:${group.key}") {
                if (group.project != null) {
                    ProjectHeader(vm, group.project, group.inOrder, isCollapsed) { collapsed[group.key] = !isCollapsed }
                } else {
                    GroupHeader(vm, group.title, Icons.Default.Notes, group.inOrder, isCollapsed, fileTag = "input",
                        onToggle = { collapsed[group.key] = !isCollapsed })
                }
            }
            if (!isCollapsed) items(group.shown, key = { it.id }) { HistoryCard(it, vm, onReuse) }
        }
    }
}

/**
 * A History group. [inOrder] is the order clips were made in (for Play all and ZIP numbering);
 * [shown] is the order they are listed in. [project] is set when grouping by project.
 */
private class ClipGroup(
    val key: String, val title: String, val inOrder: List<HistoryItem>, val shown: List<HistoryItem>,
    val project: String? = null,
)

/** The current project first, then the others in creation order, Unsorted last; newest clips first. */
private fun groupByProject(vm: MainViewModel): List<ClipGroup> {
    val byProject = vm.history.groupBy { it.project }
    return (listOf(vm.currentProject) + vm.projects + "").distinct().filter { byProject.containsKey(it) }.map { p ->
        val clips = byProject.getValue(p)
        ClipGroup("project:$p", projectLabel(p), clips.reversed(), clips, project = p)
    }
}

/**
 * One group per Generate press, titled with the text entered, clips in the order of its lines; newest
 * input first. Clips from before inputs were recorded are grouped by identical text.
 */
private fun groupByInput(vm: MainViewModel): List<ClipGroup> =
    vm.history.groupBy { it.inputId.ifEmpty { "text:" + it.text } }.map { (key, clips) ->
        val inOrder = clips.sortedWith(compareBy<HistoryItem> { it.inputLine }.thenBy { it.createdAt })
        val text = vm.inputs[clips.first().inputId]?.text ?: clips.first().text
        val title = text.lines().map { it.trim() }.filter { it.isNotEmpty() }.joinToString(" / ")
        ClipGroup("input:$key", title, inOrder, inOrder)
    }.sortedByDescending { group -> group.inOrder.maxOf { it.createdAt } }

/** Saves the clips from [items] as one zip with files named 1.wav, 2.wav, … */
@Composable
fun DownloadAllButton(vm: MainViewModel, fileTag: String = "", items: () -> List<HistoryItem>) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var zipping by remember { mutableStateOf(false) }
    var toExport by remember { mutableStateOf<List<HistoryItem>>(emptyList()) }
    // (audio, texts) for the zip being saved
    var contents by remember { mutableStateOf(true to false) }
    var menuOpen by remember { mutableStateOf(false) }
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        val clips = toExport
        if (uri != null && clips.isNotEmpty()) {
            zipping = true
            scope.launch {
                val message = vm.exportZip(clips, uri, audio = contents.first, texts = contents.second)
                zipping = false
                Toast.makeText(context, message, Toast.LENGTH_LONG).show()
            }
        }
    }
    var partsName by remember { mutableStateOf("") }
    // Split ZIPs: pick a folder once, then every part is saved into it.
    val folderLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        val clips = toExport
        if (uri != null && clips.isNotEmpty()) {
            zipping = true
            scope.launch {
                val message = vm.exportZipParts(clips, uri, contents.first, contents.second, partsName)
                zipping = false
                Toast.makeText(context, message, Toast.LENGTH_LONG).show()
            }
        }
    }
    fun export(audio: Boolean, texts: Boolean, name: String, inParts: Boolean = false) {
        menuOpen = false
        contents = audio to texts
        toExport = items()
        val stamp = SimpleDateFormat("yyyyMMdd_HHmm", Locale.US).format(Date())
        // The project's name in the file name, with only characters that are safe in file names.
        val tag = fileTag.replace(Regex("[^\\p{L}\\p{N}_-]+"), "_").trim('_').take(30).let { if (it.isEmpty()) "" else "${it}_" }
        if (inParts) {
            partsName = "voxcpm_$tag${name}_$stamp"
            Toast.makeText(context, "Choose a folder for the parts", Toast.LENGTH_SHORT).show()
            folderLauncher.launch(null)
        } else {
            launcher.launch("voxcpm_$tag${name}_$stamp.zip")
        }
    }
    // Offer parts only when the full ZIP would be over the limit.
    val sizes = remember(menuOpen) {
        if (menuOpen) items().let { vm.zipSize(it, true, false) to vm.zipSize(it, true, true) } else 0L to 0L
    }
    Box {
        OutlinedButton(onClick = { menuOpen = true }, enabled = !zipping) {
            Icon(Icons.Default.FolderZip, null)
            Spacer(Modifier.width(6.dp))
            Text(if (zipping) "Zipping…" else "Download all (ZIP)")
        }
        DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
            DropdownMenuItem(
                text = { Text("Audio only (1.wav, 2.wav…)") },
                leadingIcon = { Icon(Icons.Default.AudioFile, null) },
                onClick = { export(audio = true, texts = false, name = "clips") },
            )
            DropdownMenuItem(
                text = { Text("Texts only (1.txt, 2.txt…)") },
                leadingIcon = { Icon(Icons.Default.Description, null) },
                onClick = { export(audio = false, texts = true, name = "texts") },
            )
            DropdownMenuItem(
                text = { Text("Audio + texts") },
                leadingIcon = { Icon(Icons.Default.FolderZip, null) },
                onClick = { export(audio = true, texts = true, name = "clips_texts") },
            )
            if (sizes.first > ZIP_PART_LIMIT || sizes.second > ZIP_PART_LIMIT) {
                HorizontalDivider()
                Text(
                    "Over 20 MB (about ${sizes.second / 1_000_000} MB): save in parts under 20 MB each",
                    style = MaterialTheme.typography.labelSmall,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                )
                if (sizes.first > ZIP_PART_LIMIT) {
                    DropdownMenuItem(
                        text = { Text("Audio only, in parts") },
                        leadingIcon = { Icon(Icons.Default.AudioFile, null) },
                        onClick = { export(audio = true, texts = false, name = "clips", inParts = true) },
                    )
                }
                DropdownMenuItem(
                    text = { Text("Audio + texts, in parts") },
                    leadingIcon = { Icon(Icons.Default.FolderZip, null) },
                    onClick = { export(audio = true, texts = true, name = "clips_texts", inParts = true) },
                )
            }
        }
    }
}

/** A group's heading in History: fold/unfold, Play all, a ZIP of just this group, and an optional menu. */
@Composable
private fun GroupHeader(
    vm: MainViewModel,
    title: String,
    icon: ImageVector,
    clips: List<HistoryItem>,
    collapsed: Boolean,
    fileTag: String,
    onToggle: () -> Unit,
    menu: (@Composable (close: () -> Unit) -> Unit)? = null,
) {
    var menuOpen by remember { mutableStateOf(false) }
    Card(
        Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer),
    ) {
        Column(Modifier.padding(horizontal = 8.dp, vertical = 4.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = onToggle) {
                    Icon(if (collapsed) Icons.Default.ExpandMore else Icons.Default.ExpandLess, if (collapsed) "Show" else "Hide")
                }
                Icon(icon, null)
                Spacer(Modifier.width(8.dp))
                Text(
                    "$title (${clips.size})",
                    Modifier.weight(1f), style = MaterialTheme.typography.titleMedium,
                    maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
                if (menu != null) {
                    Box {
                        IconButton(onClick = { menuOpen = true }) { Icon(Icons.Default.MoreVert, "Options") }
                        DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
                            menu { menuOpen = false }
                        }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = { vm.playAll(clips) }) {
                    Icon(Icons.Default.PlayArrow, null); Spacer(Modifier.width(4.dp)); Text("Play all")
                }
                DownloadAllButton(vm, fileTag = fileTag) { clips }
            }
        }
    }
}

/** A project's heading: the group heading plus rename and delete. [clips] are in the order made. */
@Composable
private fun ProjectHeader(vm: MainViewModel, project: String, clips: List<HistoryItem>, collapsed: Boolean, onToggle: () -> Unit) {
    var renaming by remember { mutableStateOf(false) }
    var deleting by remember { mutableStateOf(false) }
    GroupHeader(
        vm, projectLabel(project), Icons.Default.Folder, clips, collapsed, fileTag = project, onToggle = onToggle,
        menu = if (project.isEmpty()) null else { close ->
            DropdownMenuItem(
                text = { Text("Rename project") },
                leadingIcon = { Icon(Icons.Default.Edit, null) },
                onClick = { close(); renaming = true },
            )
            DropdownMenuItem(
                text = { Text("Delete project (keeps clips)") },
                leadingIcon = { Icon(Icons.Default.Delete, null) },
                onClick = { close(); deleting = true },
            )
        },
    )
    if (renaming) {
        NameDialog(
            title = "Rename project",
            initial = project,
            confirmLabel = "Rename",
            onDismiss = { renaming = false },
            onConfirm = { renaming = false; vm.renameProject(project, it) },
        )
    }
    if (deleting) {
        AlertDialog(
            onDismissRequest = { deleting = false },
            title = { Text("Delete project “$project”?") },
            text = { Text("Its ${clips.size} clips are kept and move to Unsorted.") },
            confirmButton = { TextButton(onClick = { deleting = false; vm.deleteProject(project) }) { Text("Delete") } },
            dismissButton = { TextButton(onClick = { deleting = false }) { Text("Cancel") } },
        )
    }
}

@Composable
fun HistoryCard(item: HistoryItem, vm: MainViewModel, onReuse: ((HistoryItem) -> Unit)?) {
    val context = LocalContext.current
    var pendingExport by remember { mutableStateOf<HistoryItem?>(null) }
    val exportLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("audio/wav")) { uri ->
        val target = pendingExport
        if (uri != null && target != null) vm.exportTo(target, uri)
        pendingExport = null
    }

    var editing by remember { mutableStateOf(false) }
    if (editing) {
        RegenerateDialog(
            item = item,
            onDismiss = { editing = false },
            onConfirm = { text, newSeed ->
                editing = false
                vm.regenerate(item, text, newSeed)
            },
        )
    }
    val regenerating = vm.regeneratingId == item.id

    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp)) {
            Text(item.text, maxLines = 3, overflow = TextOverflow.Ellipsis)
            val meta = buildList {
                add(item.mode)
                if (item.options.engine != "voxcpm") add(vm.engineName(item.options.engine))
                if (item.control.isNotBlank()) add("“${item.control}”")
                if (item.options.emotion.isNotEmpty()) {
                    add("${item.options.emotion} ${(item.options.emotionStrength * 100).toInt()}%")
                }
                item.options.language.takeIf { it.isNotEmpty() && it != "auto" }?.let {
                    add(EngineOptions.LANGUAGE_NAMES[it] ?: it.uppercase())
                }
                item.durationSec?.let { add("%.1fs".format(it)) }
                item.seed?.let { add("seed $it") }
                add(DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(item.createdAt)))
            }.joinToString(" · ")
            Text(meta, style = MaterialTheme.typography.bodySmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
            var moving by remember { mutableStateOf(false) }
            TextButton(onClick = { moving = true }, contentPadding = PaddingValues(horizontal = 0.dp)) {
                Icon(Icons.Default.Folder, null, Modifier.size(16.dp))
                Spacer(Modifier.width(4.dp))
                Text(projectLabel(item.project), style = MaterialTheme.typography.labelMedium, maxLines = 1)
            }
            if (moving) {
                MoveToProjectDialog(vm, item.project, onDismiss = { moving = false }) { project ->
                    moving = false
                    vm.moveToProject(item, project)
                }
            }
            if (regenerating) {
                Spacer(Modifier.height(8.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(vm.progressText.ifEmpty { "Regenerating…" }, Modifier.weight(1f), style = MaterialTheme.typography.bodySmall)
                    TextButton(onClick = vm::cancelGeneration) { Text("Stop") }
                }
                val fraction = vm.progressFraction
                if (fraction != null) {
                    LinearProgressIndicator(progress = { fraction }, modifier = Modifier.fillMaxWidth())
                } else {
                    LinearProgressIndicator(Modifier.fillMaxWidth())
                }
            }
            vm.regenerateResult?.takeIf { it.first == item.id && !regenerating }?.let { (_, message, failed) ->
                Text(
                    message,
                    style = MaterialTheme.typography.bodySmall,
                    color = if (failed) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                )
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                val playing = vm.playingId == item.id
                IconButton(onClick = { vm.togglePlay(item) }) {
                    Icon(if (playing) Icons.Default.Stop else Icons.Default.PlayArrow, if (playing) "Stop" else "Play")
                }
                IconButton(onClick = {
                    pendingExport = item
                    exportLauncher.launch("voxcpm_${item.id.take(8)}.wav")
                }) { Icon(Icons.Default.Download, "Save to device") }
                IconButton(onClick = {
                    val uri = FileProvider.getUriForFile(
                        context, "${context.packageName}.files", item.file(vm.historyDir),
                    )
                    val send = Intent(Intent.ACTION_SEND)
                        .setType("audio/wav")
                        .putExtra(Intent.EXTRA_STREAM, uri)
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    context.startActivity(Intent.createChooser(send, "Share audio"))
                }) { Icon(Icons.Default.Share, "Share") }
                IconButton(onClick = { editing = true }, enabled = !vm.isGenerating) {
                    Icon(Icons.Default.Refresh, "Edit text and regenerate")
                }
                if (onReuse != null) {
                    IconButton(onClick = { onReuse(item) }) { Icon(Icons.Default.ContentCopy, "Reuse settings") }
                }
                IconButton(onClick = { vm.delete(item) }, enabled = !regenerating) { Icon(Icons.Default.Delete, "Delete") }
            }
        }
    }
}

@Composable
private fun RegenerateDialog(item: HistoryItem, onDismiss: () -> Unit, onConfirm: (String, Boolean) -> Unit) {
    var text by remember { mutableStateOf(item.text) }
    var newSeed by remember { mutableStateOf(true) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Regenerate clip") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                OutlinedTextField(
                    value = text,
                    onValueChange = { text = it },
                    label = { Text("Text") },
                    modifier = Modifier.fillMaxWidth().heightIn(min = 120.dp),
                )
                Spacer(Modifier.height(8.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = newSeed, onCheckedChange = { newSeed = it })
                    Text("New random take (different seed)", style = MaterialTheme.typography.bodyMedium)
                }
                Text(
                    "Uses the same voice settings as before. The new audio replaces this clip.",
                    style = MaterialTheme.typography.bodySmall,
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { onConfirm(text, newSeed) }, enabled = text.isNotBlank()) { Text("Regenerate") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
