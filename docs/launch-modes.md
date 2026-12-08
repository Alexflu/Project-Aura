# Avatar companion and Voice only

Both modes use the same conversation engine, voice service, profile, saved chats,
microphone settings and private workspace. Choose **Switch to Voice only** or
**Switch to Avatar companion** from the tray menu. Switching closes the current
call and windows, then restarts the app in the selected mode. It does not unmute,
resume a paused profile, change the model, or delete work. The choice persists.

- **Avatar companion** shows the selected model and offers the studio and opted-in
  offline creative sessions.
- **Voice only** starts quietly in the notification area. No avatar is constructed
  and no idle creative worker runs. **Open conversation** opens the chat window;
  closing it returns to the tray. The saved workspace remains available to open.

The tray also offers **Start / end voice call**, **Mute / unmute microphone**,
**Pause / resume**, **Restart Aura** and **Quit Aura**. Closing a window leaves the
app available; Quit exits it. A taskbar button appears for an open normal window.

Command-line alternatives:

```powershell
ProjectAura.exe --avatar
ProjectAura.exe --voice-only
ProjectAura.exe --voice-only --chat
```

Source launches accept the same flags through `python run_aura.py`. `--data`
selects a separate profile. A second launch with a mode flag asks the existing
instance for that profile to switch. Only one instance owns the profile.

## Hey Aura

In **Voice settings**, enable **Listen locally for “Hey Aura” between calls** and
unmute the microphone. Both launch modes initialize the shared chat service even
when the window is hidden. Wake recognition runs locally using the Windows
English (United States) speech recognizer and the Windows default microphone.
It accepts “Hey Aura”, “Okay Aura” and “Hello Aura”. The call microphone can be
selected separately. Pause or mute stops wake listening.

The GPT conversation still requires internet, a signed-in Codex account and the
compiled codexAura engine with realtime support. It is not an offline voice model.
The local creative studio can operate offline with its installed Ollama model.

If the conversation engine cannot be found, use **Voice settings → Conversation
engine…** to choose the compiled fork's `codex.exe`. `AURA_CODEX_EXE` overrides this
per-profile setting. Source builds look beside the checkout; portable builds also
look for `codexAura/codex-rs/target/{release,debug}/codex.exe` alongside their nearby
installation folders. The packaged app uses its bundled `bridge/AuraMCP.exe` for
the Aura connection and does not need an external Python interpreter.

Synthetic recognition and transport tests cannot establish that a particular
microphone, speaker or live call works. Use the existing microphone meter and call
controls to see their current state; the app preserves saved mute and pause.
