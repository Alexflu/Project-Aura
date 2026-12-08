# Direct chat with Aura

**Chats & memories** now keeps an optional local archive of Aura text and voice
transcripts, imported conversations and personal notes. See [Local chats and memories](chat-memory.md)
for importing older history, searching, editing, exporting and forgetting it.

Project Aura now hosts a text chat interface backed by the locally compiled
Alexflu/codexAura fork. The companion and chat share one window and launch together;
the Codex engine runs as a hidden child process. This is a source installation,
not a new distributable Windows release.

## Open it

- `python run_aura.py --chat` opens the source conversation panel without Unreal.
- **Launch Aura Desktop.cmd** opens the current companion using the saved model;
  **Launch Aura 2D Studio.cmd** opens its controls and chat. The tray menu includes
  **Private workspace**, **Restart Aura**, and **Quit Aura**.
- For an existing Windows startup entry, target this checkout's virtual-environment
  `pythonw.exe` with `run_aura.py --desktop`, using absolute paths. Preserve any
  administrator setting explicitly chosen by the owner. No startup task or system
  privilege change is installed automatically. The separate Unreal launcher does
  not use the 2D model selection. The per-profile guard prevents duplicate 2D hosts.
- There is no floating status badge. Aura's existing subtle attentive pose responds
  to a connected, enabled call microphone; local wake standby does not claim an
  active call. Exact microphone, mute and connection status remain in chat.
- Closing the desktop conversation hides it and preserves voice and history.
  Use the system tray's **Quit Aura** to end listening and close the companion
  and chat engine.
- `python run_aura.py --chat` opens the same panel in 2D Aura Studio, without Unreal.
- The native fork must be built at `../codexAura/codex-rs/target/release/codex.exe`
  or `debug/codex.exe`. `AURA_CODEX_EXE` can specify another compiled executable.
  This client never silently substitutes an installed upstream release.
- Sign in to Codex first. Aura reuses that account and the configured model without
  copying credentials or modifying the shared Codex configuration. Internet access
  to the model service is required; this is not an offline language model.
- The existing `project_aura` MCP Python environment is reused. Install
  `requirements-mcp.txt` if setting up a new machine. The connection is scoped to
  this window's Aura profile. Other MCP servers and Codex Apps are disabled only
  in the child process; the user's saved configuration remains unchanged.

## Conversation controls

Saved conversations open at the latest message, including when chat starts hidden.
Scrolling up keeps your place while replies update. The Windows read-aloud button
has been removed from chat.

Use Studio's **Chat** tab for conversation and its other tabs for appearance,
models and presence. Drag the floating character to move her; her right-click
menu includes **Larger**, **Smaller**, docking and Studio controls. These 2D
controls are separate from the experimental Unreal companion's controls.

Below the conversation, one waveform button changes from **Start call** to
**End call**. Speak naturally; Sol can reply and accept interruptions.
**Mute mic** pauses call input and local wake listening; **End call** releases
the cloud call and playback. If local wake listening is enabled, it returns to
standby. **Companion controls → Voice settings** contains the call microphone,
speaker output, wake phrase setting and silence timeout. That page scrolls on
shorter windows. Device choices load even with wake listening off. The standalone
Studio chat retains a separate Voice settings window.
The mute button combines a microphone icon and input meter: its capsule fills and
bars light green when sound arrives, with explicit Quiet, Standby and Muted states.
Call input uses measured microphone audio; standby uses the local Windows
recognizer's input level. Playback cannot light the input meter, and stale,
muted or paused input clears it. No separate call window is needed.
The hidden audio host uses a fresh browser profile for each session, so old local
pages cannot be restored. Aura tracks the actual host processes, keeps their
windows hidden, and closes them before stopping its local voice server. On launch,
it also retires older Aura voice hosts whose own local server has already closed.
**Voice settings → Speaker output** selects the playback device for both Sol's
reply and the ready tone. The choice is saved by device name and resolved again
when the audio host restarts. An unavailable output is reported rather than
silently sending speech elsewhere. The Windows default output is unchanged.
The call uses the same conversation and Codex sign-in as text chat. No API key is
needed for this WebRTC route. The older raw WebSocket route requires API-key auth
and is not used. Sol is a voice selection; it does not change your text model.

Each call explicitly loads up to 48 recent text/voice messages and the latest
shared Aura checkpoints. The **About Alex and Aura** checkpoint (task ID
`aura-companion-context`) supplies the local user's identity and project context;
it can be inspected, edited, or forgotten in Task memory. Identity context is
profile-scoped, not hardcoded for every installation. Up to four latest task
checkpoints are included, with identity kept first and source labels preserved.
Memory must be enabled and shared, and Aura's connection must be enabled and
unpaused. Changes apply to the next call; they do not erase context already sent
to an ongoing conversation. Text chat refreshes these notes when opened/reconnected.

This carries opted-in Project Aura notes and this app's chat history. It does not
automatically import every previous ChatGPT conversation. The generic Codex
workspace/recent-chat scan is disabled for voice; explicit current-chat history
and shared Aura context are used instead.

The hidden audio host uses an isolated Chrome/Edge app profile, without browser tabs
or your personal browsing profile. Aura grants microphone permission only to that
host's current loopback origin in its own profile. It is launched and closed by
Aura; hiding chat does not unload it. Audio flows
directly to OpenAI's voice service; a token-protected loopback connection carries
signaling, transcripts and speaker loudness to Aura. No audio files are saved by
Aura. Voice transcripts appear in chat and reopen from Codex's durable timeline.
Aura's mouth follows received speech loudness, not individual phonemes.

Local standby is an optional saved setting under **Voice settings**.
Windows' installed en-US recognizer listens for **Hey Aura**, **Okay Aura**, or
**Hello Aura** using the Windows default microphone. Standby audio stays on the PC
and is not recorded. A recognized phrase starts the existing Sol call; wait for the
brief ready tone before speaking your request. The wake phrase is not copied into
the chat. This is phrase detection, not speaker authentication.

When standby is enabled, a call returns to it after **90 seconds of silence** by
default. Choose 30/60/90/180/300 seconds or Never under **Voice settings**.
Say **that's all for now** as a complete utterance to end the call immediately
after transcription and return to standby. Addressing Aura or adding a short
thank-you also works. Only completed user speech triggers this; Aura's replies,
partial transcripts and longer sentences mentioning the phrase do not. It uses
the same microphone-release path as End call, preserves the chat and respects
the saved wake/mute settings.
Microphone activity, Aura's audio, and an active delegated task postpone the timeout.
Background noise can postpone it too. Mute persists across restarts and stops the
local recognizer as well as call input. Pause, Stop in chat, quitting Aura, switching
conversations, or reconnecting closes the voice connection and recognizer. Resume
reopens standby when enabled. Switching conversations or reconnecting restores
standby after the selected conversation opens. An unresponsive audio host stops listening.
Temporary signaling failures retry with bounded backoff. When the local connection
returns, standby resumes unless the user muted/stopped it or the voice service
reported an error. An interrupted cloud call releases its microphone; only a new
wake phrase or Start call begins another.

With standby enabled, launching the desktop companion starts the hidden audio host
and local listening. Otherwise the microphone stays off until Start
call. No automatic cloud retry is made on errors; resume explicitly using Start
call or the wake setting. Sol's account/session limits still apply. This provides
local readiness while the PC/app is awake, not unlimited cloud conversation.

Enter sends a message; Shift+Enter inserts a newline. **Stop reply** appears only
while a text reply is running and interrupts that reply without ending a call.
The small connection indicator shows the chat connection. Transport failures
automatically restart the engine and resume the selected saved conversation,
with bounded backoff. Clicking the indicator retries manually. Unsent drafts are
preserved; interrupted messages are not automatically resent. Sign-in or setup
errors stay visible instead of retrying indefinitely.
New chat starts a separate conversation; use the dropdown to return to an earlier
one. Empty new chats are saved too, so reconnecting does not create duplicates.

Use **Start call** for Sol. **Companion controls → Follow audio from the ChatGPT
app** remains a separate option for voice in that app and keeps its saved settings.

Chat replies are generated by Codex's configured online model. Codex retains the
conversation in its normal local history; an Aura profile's `.chat.json` sidecar
stores only conversation IDs, titles and the selected conversation. This history
is separate from Aura's optional task checkpoints and is not removed by resetting
avatar preferences. Optional local history sync is controlled in Chats & memories;
cloud-only chats still require an export.

## Tools and review

Chat reads Codex's effective configuration for this project when opening or resuming
a conversation. It honors the configured sandbox_mode: read-only,
workspace-write, or danger-full-access (Full Access). If no mode is configured,
Aura retains its read-only default. The engine still enforces managed restrictions.
Changing the configured mode takes effect when the chat engine reconnects,
including for saved chats.

Windows administrator elevation is separate: commands inherit the permissions of
Aura's host/engine, subject to the selected sandbox. An elevated ChatGPT window does
not elevate a separately launched Aura process. Administrative work requires an
elevated Aura host or an explicitly approved elevated command.

For a local installation configured to require administrator launches, the marker
%LOCALAPPDATA%/ProjectAura/administrator-required enables the Windows elevation
check in both desktop entry points. A non-elevated launch requests Windows RunAs
and exits; declining elevation does not open an unprivileged companion. The
Project Aura - Administrator at sign-in task runs this installation with highest
privileges, and the existing startup shortcut starts that task. Configuration and
restart verification results are in %LOCALAPPDATA%/ProjectAura/Administrator.
This setting does not alter Windows UAC or the engine's command approvals.

The Windows audio browser also receives --do-not-de-elevate, so an approved
administrator host retains its token rather than spawning a replacement browser
that can lose the local voice page. This applies only to Aura's own browser
launch and does not disable the browser renderer sandbox.

Aura keeps approvalPolicy: on-request. Command/file approval requests show the
exact request in a separate window with Allow once and Decline. Unsupported permission
or tool requests are declined visibly rather than granting access silently.

The standalone fork's child environment omits `CODEX_WINDOWS_REGISTERED_CORE`,
which belongs to the packaged Codex application's runner. Inheriting it from that
desktop app prevents the fork's local commands from launching with an installed-app
error. Removing this runtime selection flag preserves the configured filesystem
access and approval behavior. **Companion controls → Allow Aura to see
the screen and use mouse and keyboard** enables `aura_screen` and
`aura_computer_action` through the same MCP connection. This is independent of shell
filesystem permissions. Screen images are sent only when requested, not stored by
Aura. Image coordinates map to all monitors, including scaled/negative origins.
Input requires a fresh image from the same connection; changing the active window
invalidates it. Pause, disconnect, disabling the option or closing the companion
revokes access. Windows secure desktop/elevated apps may reject input. The tools
do not bypass those restrictions. Native GPT chats must reconnect their existing
Project Aura connection to discover added tools; the fork discovers them at startup.

The existing Aura MCP tools expose the avatar profile and opted-in task memory.
The chat archive adds search, surrounding-passage retrieval, and source-labelled
personal notes through the same connection. Sol can delegate older-memory lookups
to the connected agent; these searches do not require opening a separate chat.
Appearance/performance/launch proposals still require local review. Use
**Companion controls → Open Aura Studio / review requests → Connection**. Studio
appearance tools operate on the Studio profile; the 3D outfit still uses its
existing Companion controls. A queued request is not a completed avatar action.

Pausing Aura ends voice and prevents its MCP changes and local speech; it does not
stop ordinary text chat. **Stop reply** affects only the current text reply.
The desktop conversation's close button only hides it. **Quit Aura** closes its
engine. Required local approval/input requests reopen the conversation for review.

## Validation

`python tools/unified_voice_smoke.py` exercises the actual hidden Chrome host and
combined Tk controls using an isolated profile, synthetic microphone and fake
signaling. It checks scoped microphone permission, hide/reopen with preserved
transcript, start/mute/unmute/end, hidden host windows and released tracks.
`python tools/voice_smoke.py --output-device "Voicemeeter Main Input (VB-Audio Voicemeeter VAIO)"`
uses generated speech and a real signed-in Sol call, then verifies received audio
and the test browser's Windows playback meter on that specific output. It never
opens the physical microphone. This test produces an audible reply.

`python -m unittest discover -s tests -p test_chat.py` exercises transport failure,
streaming, approval boundaries, history and UI state without model requests.
`python tools/chat_smoke.py --screenshot artifacts/chat/chat-live.png` explicitly
uses the signed-in account for a real reply, history recovery and live interruption
against an isolated Aura profile. It consumes a small amount of model usage and
leaves the diagnostic conversation in Codex history, outside the user's Aura list.

`python tools/voice_smoke.py` uses the existing development Playwright installation
and a synthetic microphone WAV to verify a real Sol call, received audio, mouth
levels, mute, shutdown, and voice-history recovery. It does not capture the physical
microphone. `test_live_voice.py` covers the loopback boundary and call lifecycle
without model usage. The implementation follows the compiled fork's
`thread/realtime/start` WebRTC v3 protocol with `voice: "sol"`; see also OpenAI's
[ChatGPT Voice description](https://help.openai.com/en/articles/20001274-chatgpt-voice).
Add `--context-check` to verify that Sol recalls a synthetic user's name and project
from shared notes without either being supplied in the spoken question.
