package app.voxcpm.studio.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import app.voxcpm.studio.MainViewModel

/** How a project is shown: "" is the group of clips without a project. */
fun projectLabel(project: String) = project.ifEmpty { "Unsorted" }

/** "Project: <name> ▾" on the Generate page; new clips go into the chosen project. */
@Composable
fun ProjectPicker(vm: MainViewModel) {
    var open by remember { mutableStateOf(false) }
    var creating by remember { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Project", style = MaterialTheme.typography.titleSmall)
        Spacer(Modifier.width(8.dp))
        Box {
            OutlinedButton(onClick = { open = true }) {
                Icon(Icons.Default.Folder, null)
                Spacer(Modifier.width(6.dp))
                Text(projectLabel(vm.currentProject), maxLines = 1, overflow = TextOverflow.Ellipsis)
                Icon(Icons.Default.ArrowDropDown, null)
            }
            DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
                (listOf("") + vm.projects).forEach { p ->
                    DropdownMenuItem(
                        text = { Text(projectLabel(p)) },
                        leadingIcon = { if (p == vm.currentProject) Icon(Icons.Default.Check, null) },
                        onClick = { open = false; vm.selectProject(p) },
                    )
                }
                HorizontalDivider()
                DropdownMenuItem(
                    text = { Text("New project…") },
                    leadingIcon = { Icon(Icons.Default.Add, null) },
                    onClick = { open = false; creating = true },
                )
            }
        }
    }
    if (creating) {
        NameDialog(
            title = "New project",
            initial = "",
            confirmLabel = "Create",
            note = "New clips go into it; History groups clips by project.",
            onDismiss = { creating = false },
            onConfirm = { creating = false; vm.createProject(it) },
        )
    }
}

/** Picks the project to move a clip into, or creates a new one. */
@Composable
fun MoveToProjectDialog(vm: MainViewModel, current: String, onDismiss: () -> Unit, onMove: (String) -> Unit) {
    var creating by remember { mutableStateOf(false) }
    if (creating) {
        NameDialog(
            title = "New project",
            initial = "",
            confirmLabel = "Create and move",
            onDismiss = onDismiss,
            onConfirm = { name ->
                vm.createProject(name)
                onMove(name.trim().take(40))
            },
        )
        return
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Move to project") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                (listOf("") + vm.projects).forEach { p ->
                    TextButton(onClick = { onMove(p) }, enabled = p != current) {
                        Icon(if (p == current) Icons.Default.Check else Icons.Default.Folder, null)
                        Spacer(Modifier.width(8.dp))
                        Text(projectLabel(p), Modifier.weight(1f))
                    }
                }
                TextButton(onClick = { creating = true }) {
                    Icon(Icons.Default.Add, null); Spacer(Modifier.width(8.dp)); Text("New project…")
                }
            }
        },
        confirmButton = {},
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
