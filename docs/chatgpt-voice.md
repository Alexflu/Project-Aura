# ChatGPT voice with the 3D desktop avatar

## Scope

The desktop avatar offers an opt-in **Follow ChatGPT voice** setting in
Desktop controls. Windows application audio levels drive the existing 3D mouth
snapshot. ChatGPT handles the microphone, conversation, spoken answers and
interruptions. Aura's connected memory tools continue to provide explicit task
checkpoints; audio levels do not contain words or automatically save a transcript.

Dependencies: Windows, the existing desktop audio requirements, a working 3D
renderer, and ChatGPT desktop with Voice available for the intended conversation.
No separate API account or paid API session is used by this integration.

## Use

Enable **Follow ChatGPT voice** in **Aura — Desktop controls**. In the intended
ChatGPT conversation, select **Start voice chat**. Speak normally. The avatar
follows audible replies and returns to idle during silence. The setting survives
restarts; the microphone is opened only by ChatGPT's voice controls.

**Stop Aura** disables following and stops local preview speech. **Pause**
suspends animation and metering until resumed. To stop ChatGPT speaking or using
the microphone, select **Stop voice chat** in ChatGPT. **Speak** in Aura remains a
local voice preview and temporarily takes priority over audio following.

The follower selects only Windows output sessions named `ChatGPT.exe`, across
active playback devices, and reconnects when sessions appear or restart. It never
falls back to all system sound or microphone input. Other audio played inside
ChatGPT (for example Read aloud) also animates the mouth. This is audio-level
animation, not phoneme recognition or access to ChatGPT's audio stream.

ChatGPT Voice availability varies by app version, account and rollout. A Dictate
button alone is speech-to-text, not a two-way voice session. See the
[official Voice instructions](https://learn.chatgpt.com/docs/features/voice).
