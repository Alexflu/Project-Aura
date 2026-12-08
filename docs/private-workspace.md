# Private local workspace

Aura has a local project shelf, journal, plain-text creative drafts and a provider
usage ledger. Open **Chat > Workspace**, **Your data > Private workspace**, or
`Launch Aura Workspace.cmd` / `python run_aura.py --workspace`. Windows beta.11
also includes it under the tray's **Private workspace** menu, with no Python setup;
it does not require a separate ChatGPT member seat or a public cloud workspace.

On first use, enable storage in Settings. Connected-AI sharing and usage recording
are separate choices. Local reading, writing, organization and export work without
internet access. Creative, learning, personal and development projects all use the
same shelf. Project updates require the current revision, and draft entries are
append-only with idempotent IDs. Nothing executes text saved in the journal.

## Storage and backups

By default each profile gets a sibling `<profile filename>.workspace` directory.
Before first use, choose a different drive with:

```powershell
python run_aura.py --workspace --workspace-location "D:\Aura\Private Workspace"
```

The existing profile keeps only a small `<profile filename>.workspace-location.json`
pointer. Projects, drafts, usage receipts and settings live in `workspace.sqlite3`
inside the selected folder. The application refuses to silently abandon an existing
workspace or mix a new profile into a nonempty destination. Keep workspaces outside
the source repository and public sync folders. No names or private drafts belong in
commits or published examples.

**Settings > Export workspace / backup** writes a portable JSON snapshot. A local
location pointer may also contain `backup_directory` to choose a preferred backup
drive. Backups are explicit, not scheduled. The application does not move existing
profiles, install backup services or delete exported copies. Workspace data uses
the operating-system account's file access; it is not separately encrypted.

Aura's reset clears the workspace and disables its sharing and tracking, retaining
the chosen location. Copies previously exported or sent to an AI provider are
separate. Export my data includes the workspace. Reopening a workspace does not
require a model, cloud login or network connection.

## Creative sessions and providers

### Her studio and idle creativity

**Her studio** is a private showcase with a small animated room, a project shelf,
draft history and brief creative notes. Room colors and a collection item can be
chosen by the local model after a completed session. The room uses the selected
avatar; the two bundled sprite companions can wander, look around and think there.
Pause and Reduce motion also apply to the room. Its animation is a visual presence,
not evidence of private thoughts or an external action.

Under **Character & interests > Idle sessions**, enable local creativity after
installing a local model. It is off for new profiles. Defaults are five quiet
minutes, thirty minutes between attempts and six attempts in a rolling 24 hours.
It runs only inside the open companion, with no Windows task or service. Chat,
calls, pending approvals, recent keyboard/mouse input, battery power and Pause
take priority. Unknown idle state prevents a session. There is one creative
session per workspace, including manual sessions; failed or cancelled idle
attempts still count toward the interval and daily limit. Restart does not reset
these limits, and missed time is not caught up in a burst.

The direction rotates through **free exploration**, **her interests**, and
**inspiration from yours**. Free exploration omits preferences, appearance seeds
and old drafts. Other sessions may continue an active project or take an unexpected
direction. A model can select only a project supplied in its current context;
revision conflicts preserve the user's edits. Each new draft is appended, never
written over an older draft. **Keep exploring this** records explicit user interest;
**Let this rest** excludes the project from future continuation without deleting it.

Interests record whether they came from the user, Aura's generated creative notes,
or an editable seed. Appearance supplies editable aesthetic text for known models;
other models can be described locally. This version does not run image recognition
or infer personality, identity or sexuality from clothing. It does not scrape
private chats to guess preferences. Shared connected tools can record an explicitly
requested preference with the user's words and a source reference.

### Starting character, skills and collection

The character sheet rolls four six-sided dice and drops the lowest for each of
six starting attributes. The rolls are saved once per profile and shown in the UI.
The familiar eighteen starting skills are grouped beneath the attributes; new
specialties can emerge from saved work. Untested skills start with no practice
evidence. These are playful character seeds, not measured intelligence, health,
professional qualifications or real physical ability. They never lower accuracy,
honesty or tool permission requirements.

Each successfully saved session earns 10 XP and 5 **AuraCoin**. Every 30 XP raises
the level and awards one skill point for the **user** to assign or return. Points
guide practice priorities; they do not train model weights or certify expertise.
The sheet records completed sessions, revisions and user-liked projects as evidence
alongside each area. Starting dice and skill names use the SRD reference credited
in [third-party notices](../THIRD_PARTY_NOTICES.md); progression is Aura-specific.

AuraCoin is an earned local counter with no monetary value, purchases, transfers
or blockchain. Aura can choose affordable decorations from a small local catalog:
a starter library, a plant, a star map and a listening corner. Application code
awards rewards once per successful session and checks balances; model output
cannot mint points, spend skill points or select arbitrary purchases. Inventory,
rolls, interests and session history are included in exports and cleared by reset.

Idle generation is fixed to the local Ollama adapter even if a provider extension
replaces a registry entry. No automatic cloud fallback is available. Settings are
rechecked at save time; cancellation, reset, lost leases or an edited project stop
the commit. A short local request may finish computation before cancellation is
observed, but cancelled output receives no project save or rewards.

**Let Aura choose a project** starts one invited session. The text in the entry box
can be used as a creative invitation; leave it blank to let the model choose. It
creates a creative project, a real first draft, and a source-labelled session note.
It is not limited to programming. It can also improve an existing active project.
Pause, Stop and closing the window cancel saving
the result; reported usage remains recorded. The local model may finish an
in-flight HTTP request before its connection closes.

* **GPT / Codex:** uses the configured compiled codexAura engine and signed-in
  account. It sends the invitation and recent project titles, not the entire
  private journal. The creative request uses an ephemeral, read-only thread with
  connected apps, MCP servers, shell and agent tools disabled. It asks for a
  structured text draft. Output is checked before saving; it cannot write arbitrary
  files. The request still reaches the configured model provider; local storage
  does not make hosted inference offline.
* **Local Ollama:** optional adapter for an already installed local model served
  at `127.0.0.1:11434`. Specify its model name in Settings. There are no model
  downloads, proxy forwarding, redirects or automatic cloud fallbacks. The adapter
  checks model metadata before sending the invitation and rejects remote aliases. Configure
  the Ollama server for local-only use (`OLLAMA_NO_CLOUD=1`) and keep its model
  weights on the drive you choose. See [Ollama's local configuration](https://docs.ollama.com/faq)
  and [chat API](https://docs.ollama.com/api/chat). An installed, working local
  model is required for new AI-generated work without internet access.

Other providers can implement `DraftProvider.generate(workspace, prompt, cancel)`
in `aura/workspace_runner.py` and register an adapter. Return a `DraftResult` with
the documented JSON schema. Record provider-reported usage through
`WorkspaceStore.record_usage`; never invent token counts or convert them to a
subscription percentage without an authoritative provider mapping.

### Connect an installed local runtime

Ollama's official Windows standalone ZIP can be extracted onto the same drive as
the models. Verify the release hash before using it. Connect that installation to
Aura, optionally downloading a selected local model, with:

```powershell
python tools/setup_local_model.py --runtime "D:\Programs\Ollama\runtime\ollama.exe" --models "D:\Models\Ollama" --model qwen3.5:9b --pull
```

Omit `--pull` when the model is already installed. `--data` selects another Aura
profile. This writes `local-model.json` inside that profile's workspace. Aura then
starts the configured runtime on demand when Local Ollama is selected; it does not
install a Windows service or a recurring task. New workspace windows select Local
Ollama by default once a local model is configured; GPT remains selectable.

The managed runtime listens only on loopback, disables Ollama cloud features,
keeps model weights and temporary files on the configured drives, allows one
request at a time, and unloads idle models after one minute. It leaves your system
environment unchanged. Ollama may create a small identity key in the user's
normal home directory. The adapter checks model metadata before sending content;
thinking-capable models are asked to use the output allowance for the creative
draft rather than hidden reasoning. No network download occurs simply because a
creative session starts.

The example Qwen 3.5 9B weights are separately licensed under Apache 2.0; neither
the model nor the Ollama binaries are bundled with Aura. See the
[publisher's model card](https://huggingface.co/Qwen/Qwen3.5-9B) and
[official Windows setup](https://docs.ollama.com/windows).

Any compatible MCP host can use `aura_workspace`, `aura_workspace_project`,
`aura_workspace_save_project` and `aura_workspace_add_entry`. Access requires the
normal Aura connection, an unpaused profile, workspace storage and sharing enabled.
These tools store data only; they cannot configure sharing, fabricate usage
receipts, launch workers or publish drafts. Refresh existing MCP connections after
updating Aura to discover the new tools. A cloud-only host still needs a supported
way to reach the local bridge.

## Usage and the 25% target

The first version records observed Codex text-turn usage and local-model receipts,
separating creative sessions from regular conversation. Tracking begins after
opt-in and a new/reconnected Aura engine. It does not scrape account credentials,
copy other applications' transcripts or measure ChatGPT voice usage. The workspace
window shows totals since tracking began and recent activity, not a fabricated
weekly bill. Provider totals are kept separate. Cached and reasoning counts are
subsets, not extra tokens to add again.

Codex resume notifications establish a baseline. Replayed or duplicate cumulative
events do not count as fresh consumption. Missing baselines are labelled partial;
missing receipts stay unknown. Failed/interrupted requests can consume tokens and
retain their reported usage. An account allowance snapshot includes the provider's
window duration, reset timestamp and observation time; stale data is labelled.
It reflects the account's combined use, not just Aura's independent choices.

**25% is a saved initiative target, not an enforced subscription cap or reserved
pool.** Unattended cloud sessions are disabled; opted-in local idle sessions use
their own interval and attempt limits. The creative button is a user-started
request and uses the normal configured account allowance; this version does not
change account billing, purchase credits, or prevent provider-side paid overage
already enabled on that account.

Before enabling unattended cloud work, a provider adapter must supply reliable
per-worker attribution, reset-window handling, concurrency-safe admission control
and an enforceable ceiling with room for in-flight work. Unknown usage must pause
admission. A percentage of raw tokens is not equivalent to a percentage of a
model-weighted subscription allowance. Supported OpenAI app-sharing limits may
provide a future integration route, but the current Codex connection has not been
verified to receive its own separately enforceable app allocation.

## Verification

### Studio activities and gallery (beta.12 development preview)

Idle local sessions can choose **create**, **revisit**, **explore**, **practice**,
or **rest** in the same bounded model request. Rest saves a short note and a
5–120 minute pause without inventing a draft or awarding XP or currency. The
normal cooldown and daily attempt limit also apply, including to rest decisions.
A user-started invitation can override a rest. Cancellation, pause, disabling
the workspace, changing idle settings, or resetting it invalidates an in-flight
decision before it can commit.

One in three autonomous opportunities is free exploration: tastes, appearance,
continuations and assigned practice focus are omitted. Other directions are
suggestions too; unrelated experiments and rest remain valid. Generation stays
on the local Ollama adapter with no cloud fallback. Opening the gallery never
starts a request. Voice-only mode does not run the idle creative worker.

The sprite walks to the desk during a real local or invited session, reflects on
saved work, visits the window during quiet time, and moves to her rest spot when
she chooses a pause. Ambient room motions are local animation, not additional
model calls or evidence of unsaved work. Existing sprite poses are reused;
there are no newly authored sitting or handwriting frames. Pause freezes motion,
and reduced motion keeps a stationary pose.

The gallery can search titles and purposes and filter active, resting or favorite
projects. Select a saved draft by date, compare its text with the preceding draft,
or open the full journal. Older drafts beyond the journal's latest-20 preview are
available here. **Let this rest** excludes a project from continuation;
**Resume project** makes it eligible again. **Keep exploring this** marks a user
favorite without forcing future choices. Viewing and comparing preserve originals.

`tests/test_studio_activities.py` covers rest admission and revocation, draft
history and comparisons, and station movement. `tests/test_launch_modes.py`
covers shared profile settings, Windows instance signals and portable engine
discovery. The packaged release check exercises both model options, gallery
controls, pause, and voice-only tray lifecycle with disposable data and no call.

`tests/test_workspace.py` checks location isolation, restart persistence, conflicts,
idempotent drafts, opt-in/revocation, reset, missing usage, replay and failed turns.
`tests/test_workspace_mcp.py` exercises a real MCP subprocess. Run
`python tools/workspace_smoke.py` for offline UI create/read/reopen checks. The
optional `--live-profile` argument explicitly starts one real creative request on
that profile, consumes normal provider usage and keeps the draft there.
