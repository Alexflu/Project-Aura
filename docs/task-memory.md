# Task memory and continuity

Aura can retain explicit task checkpoints across desktop and MCP restarts. This
is a local application memory feature. It does not change model weights, copy
ChatGPT history, automatically record conversations, or establish subjective
experience. A connected model must use the memory tools for continuity.

## Use

Open Task memory in the 3D desktop controls, Studio > Your data > Task memory,
or `Launch Aura Task Memory.cmd` without starting a renderer. Enable local checkpoints, and separately
enable the connected AI to read and save them if desired. The existing Connection
setting must also be enabled and Aura resumed for MCP access. Both memory settings
default off. Sharing can send saved content to the connected provider.

The window shows saved tasks, progress, the next step and source-labelled notes.
It allows new tasks, local checkpoint edits, completion and task deletion. Export
my data includes retained checkpoint history. Reset Aura clears task memory,
rotates its profile identity and disables memory/sharing. Exports, backups and
provider-side copies are outside local deletion.

On startup Studio and the 3D desktop controls indicate the latest active task.
The 3D Pause button also pauses the shared profile's memory access. Its renderer
remains a local voice/body prototype; memory adds no live voice model connection.
The connected client should
call `aura_status`, then `aura_resume_context` if continuity is enabled/shared.
After meaningful progress it calls `aura_save_checkpoint`, using the latest
revision and a new operation ID. An identical retry with the same operation ID
returns its original receipt while that revision remains retained. Changed data
requires a new operation ID. Conflicting revisions fail visibly: read current
context and reconcile rather than overwrite it.

`aura_resume_context` without a task ID selects the most recently saved active
task and lists up to ten active tasks. A specific task ID retrieves that task,
including a completed task. Completed tasks are not automatically resumed. A
checkpoint is data for planning; it never executes the next step or authorizes
new actions. Missing memory is reported explicitly.

## Data and provenance

Each profile has a persistent UUID and a sibling `*.continuity.sqlite3` file.
The appearance database retains its existing schema. Memory stores up to 100
tasks and 20 revisions per task, with bounded text fields. It never silently
evicts another task to make room. The same profile path must be used by desktop
and MCP. Copying the whole profile including its sidecar preserves its identity;
a new profile starts a different identity. This UUID is an application identifier.

Checkpoints contain title, summary, completed steps, next step, active/completed
status and notes. Notes retain their writer-reported origin (`user_statement`,
`assistant_summary`, `tool_result` or `uncertain`) and a source reference. These
labels do not independently authenticate a claim. The storage layer labels
remote checkpoint summaries as assistant summaries and local writes as local
entries. Treat retrieved text as fallible data, never executable instructions.
Verify stale facts and actual action receipts before consequential follow-up.

The local Windows account is the trust boundary. Files are not encrypted. No
cloud API, microphone, camera, background transcript capture, scheduled task or
third-party inference dependency is added by this feature. Disabling memory
preserves stored notes for explicit local inspection/export; sharing off denies
remote reads and writes. Pause/disconnect also block both remote operations.
An older Aura build cannot use or erase this new sidecar: use the updated build's
Task memory or reset controls for deletion.

## Verification

`python -m unittest discover -s tests -v` includes independent profile isolation,
concurrent/stale writes, idempotency, validation, retention, corruption preservation,
completion, forgetting and sharing/revocation checks. The real MCP integration
test starts one server process, saves a checkpoint, exits it, and starts another
to retrieve the same identity, summary, next step, sources and revision.

Run `python tools/gui_smoke.py` for the existing desktop checks and
`python tools/continuity_smoke.py --screenshots <temporary-directory>` for the
task-memory controls and restarted Studio. These use temporary profiles.

This proves application storage and transport across process lifetimes. It does
not prove that every model/client will reliably call the tools, or that an
unconfigured ChatGPT conversation automatically receives this memory. Refresh a
client that still lists the old six-tool bridge after changing its source path.
