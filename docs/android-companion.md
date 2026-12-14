# Android phone preview

Use a paired Android phone to continue the conversation already selected in Aura
on your Windows PC. The phone is an audio client; your conversation engine,
account sign-in, saved history and desktop tool approvals stay on the PC.

This is an early tester route. The portable Windows beta.11 remains the easy
desktop-only download; phone preview 0.2.3 requires the current source gateway
and a separately compiled, configured codexAura engine. The APK does not supply
an AI account or a standalone assistant.

## Before pairing

- Android 11 or later, with microphone permission and Internet access for calls.
- Windows source setup with Tk, desktop dependencies and
  `python -m pip install -r requirements-phone.txt` in the same virtual environment.
- A working [direct chat](https://github.com/Alexflu/Project-Aura/blob/main/docs/direct-chat.md)
  using the supported codexAura fork and your own service access.
- PC awake and running Aura; phone and PC on the same reachable local network.
  PC Ethernet and phone Wi-Fi are fine. Guest-network isolation can block the
  connection. Away-from-home access is not implemented.

## First call

1. Download the preview APK and matching SHA-256 receipt from
   [official releases](https://github.com/Alexflu/Project-Aura/releases).
   Verify the hash before installation. This preview is development-signed and
   sideloaded; it is not a Play Store release.
2. On the PC, open the conversation you want to continue. In **Voice settings**,
   choose **Pair phone…**. Scan its QR link or paste it into **Pair with PC** in
   the phone app. The link is secret, single-use and expires after five minutes.
3. Grant microphone permission, then press **Start listening** while the phone
   app is visible. Say **Hey Aura** and wait for the ready tone before speaking.
4. For a continuity check, tell desktop Aura a fresh phrase, wait for the reply,
   then ask for that phrase on the phone. Both sides should appear in the same
   selected desktop conversation, without searching other chats.

The phone waits while the PC is finishing or saving a reply. The gateway rechecks
the selected conversation before starting voice; it does not create a new chat,
clone one or search older conversations. Changing the selected desktop chat
changes the target for the next phone call. Recent history is bounded by the
voice service's context budget, so this is not unlimited recall.

Say **That's all for now** to return to local wake listening, or **Stop listening**
to release the microphone entirely. **Keep this call open** disables the timeout
for that call; **Use the usual timeout again** restores it. App and notification
controls also provide End call and Stop listening.

## Privacy and practical limits

Standby recognition runs on the phone with the bundled English Vosk model.
Active voice uses the configured online service. The phone stores a revocable
pairing credential encrypted with Android Keystore, not the PC's account password
or API key. HTTPS pins the paired PC certificate. Port 27985 must be reachable on
the LAN; no router forwarding or global firewall changes are made automatically.
Re-pair if the PC address changes. **Forget PC** and desktop **Revoke phone access**
remove access. Pause on the PC blocks calls.

Listening uses an ongoing microphone-service notification and a wake lock. After
a phone reboot, force-stop or process termination, reopen the app and press Start
listening; it does not silently activate a microphone from a boot receiver.
Locked-screen wake, long idle, Bluetooth, incoming-call recovery and battery cost
still need broader physical-device testing. Do not promise unattended availability.

The maintainers verified a physical Android 11 voice call and a fresh-phrase
continuity check. Automated checks cover selected-thread binding, waiting for a
saved reply, cancellation, context sharing, pairing and call ownership. This
does not certify every handset or a clean Windows installation.

If a test fails, record which step failed, PC/app/phone versions, whether the
desktop reply had finished, and a redacted error. Keep pairing links, credentials,
private transcripts and profile databases out of public reports. Capture the
failure before resetting, reinstalling or changing conversation selection.
