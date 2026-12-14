# Project Aura

A free, open-source experiment in persistent AI embodiment, supported by optional contributions. Give an AI a visual presence, a workspace and controlled ways to participate alongside you.

Desktop companion. Digital familiar. Occasionally arrives by helicopter.

[Beta downloads and demo](https://github.com/Alexflu/Project-Aura/releases) · [Creator rig standard](docs/model-standard.md) · [Contributing](CONTRIBUTING.md)

**New testers:** start with the portable Windows beta.11 below for the animated
companion and local studio. The optional [Android phone preview](docs/android-companion.md)
continues your selected source-desktop conversation on the same LAN. It requires
the current source gateway and a configured codexAura engine; it is not included
in the beta.11 Windows ZIP. Use your own profile and account, then verify one
fresh phrase before relying on continuity. Locked-screen and interruption
recovery remain under testing.

## Animated companions and a private creative studio

**Included in Windows beta.11 and the current source version.** Original Aura is the default;
Anthropomorphic Aura and the existing classic and jointed models remain options.
These GIFs play the actual bundled frames through Aura's sprite player.

| Original Aura | Anthropomorphic Aura |
| --- | --- |
| ![Original Aura walks, waves, jumps and looks around](docs/images/original-aura-motion.gif) | ![Anthropomorphic Aura walks, waves, jumps and looks around](docs/images/anthropomorphic-aura-motion.gif) |

The anthropomorphic model came from the ChatGPT Work Pets skill. Original Aura
uses the same reference-led animation workflow with her original 2D design.
The artwork runs locally in Aura's independent renderer, with roaming and
chat-activity reactions. [Make or import your own Pets model](docs/pets-as-models.md)
includes a prompt for GPT, a converter and the supported export format.
Each model includes provenance, a checksum and an artwork license.

![Actual Aura studio room rendered with a disposable demonstration profile](docs/images/private-studio.png)

The [private workspace](docs/private-workspace.md) keeps projects, drafts,
creative notes and observed usage on a drive you choose. An optional local
Ollama model can create and revise small projects during quiet periods, including
free exploration beyond supplied preferences. This is opt-in and bounded;
unattended cloud generation is disabled. The planned 25% allowance is currently
an advisory tracking target, not an enforced provider quota.

Her studio displays the selected model, a room collection and a playful
character sheet. User-spent skill points guide practice. AuraCoin is a local
collection counter with no monetary value. Demo media uses public artwork and
disposable data.

Start with [Windows setup](docs/windows-setup.md) or the
[contributor quickstart](docs/contributor-quickstart.md). **Launch Aura Desktop.cmd**
opens the floating companion and system tray, with **Open Studio**, **Private
workspace**, **Pause / resume**, **Restart Aura** and **Quit Aura**. Closing
Studio keeps the companion available. **Launch Aura 3D Desktop.cmd** retains the
separate Unreal prototype and its local asset requirements.

The [Agensi instruction pack](docs/agensi-listing.md) helps a compatible AI client
set up Aura, import a model and configure a private workspace. It contains
instructions, not a hosted AI service or the Pets skill.

## Windows beta 0.7.0-beta.11

[Download the Windows x64 ZIP](https://github.com/Alexflu/Project-Aura/releases/download/v0.7.0-beta.11/ProjectAura-0.7.0-beta.11-windows-x64.zip)
and extract the entire folder. Open **ProjectAura.exe**; Python is included.
Original Aura starts as the floating companion. Use her tray icon for **Open
Studio**, **Private workspace**, **Pause / resume** and **Quit Aura**.
The private studio works locally. Optional offline creative generation requires
a separately installed Ollama runtime/model; neither is bundled in this download.
See the [release notes](docs/release-0.7.md) for changes and validation.

**New development direction: real-time 3D embodiment.** The first
[Skeleton Zero harness](docs/skeleton-zero.md) adds an offline semantic controller
and a compiled Unreal stage with a real skeletal mannequin and optional assembled
MetaHuman. After the documented local setup, open `Launch Skeleton Zero.cmd`, or
`Launch Aura MetaHuman Demo.cmd` for body movement and synthetic jaw animation.
The body now blends locally installed Epic idle/walk animation clips with Aura's
procedural gaze and gestures; foot planting and stride matching remain open.
Audio lip sync and live conversation remain open. Follow the [3D roadmap](docs/roadmap.md) and
[behavior protocol](docs/behavior-protocol.md). The downloadable beta below is 2D.
The separate `tools/unreal_speech.py --text "Hello"` prototype adds local Windows
speech with volume-driven jaw motion; it does not yet produce phoneme lip sync.

**3D desktop presence is now available as a local prototype:** after the Unreal
setup, open **Launch Aura 3D Desktop.cmd**. Aura appears in a transparent, always-on-top
overlay. Drag the character to move her; use the control panel for local speech,
pause and close. Right-clicking Aura also closes the session. This still uses the
temporary MetaHuman appearance and requires the local Unreal installation.

The beta includes a floating illustrated avatar, appearance customization, local speech and audio-driven mouth movement, equipment slots, visual spells, an optional narrated entrance/tutorial and a local MCP bridge. The entrance runs inside the program using the same renderer as the demo video.

Extract the **entire** Windows ZIP and open `ProjectAura.exe`. Keep `_internal`, `bridge`, `docs` and `examples` in place. Close older Aura versions before opening the new build. Existing preferences remain in your Windows profile. Starting with beta 4, opening the packaged app checks for a newer official release and switches to it after verification. No Windows startup task or background checker is installed. See [Updates](docs/updates.md) for offline use and disabling checks. The title bar shows the running version.

- Aura starts floating with a tray icon. **Controls → Menu** opens Studio or hides/restores the tray icon. Relaunch Aura to recover Studio in the existing instance. **Menu → Quit** exits. Ctrl+Space works while Aura has focus; Shift-hover is optional.
- Open **Controls** or press Ctrl+Space, then use arrow keys to select a wheel action and Enter or Space to activate it. Escape closes the wheel and returns keyboard focus to the previous control.
- Choose **Entrance & guided tour** for the 64-second local performance. Sound starts off. Pause, replay, close or use **Try this feature** to open the relevant controls. Tour previews do not overwrite your saved appearance.
- Use **Appearance** for Tactical Ops / Stealth Striker, short or long hair, palettes and undo. Illustrated accessory and silhouette editing still need more artwork.
- Use **Equipment** to equip or remove a dagger, satchel, focus and a fire/ice/lightning spell. Equipment is saved. Reveal/stow is a floating prop animation, not a rigged hand grip.
- In **Presence → Music reaction**, select gentle nodding, dancing with speakers, headbanging, or headphones and a book. Requires a layered model and an explicitly followed audio source. This is loudness-reactive, stylized movement, not automatic beat/genre recognition. Props are temporary; your saved outfit and inventory are untouched.
- Use **Presence** for local speech or WAV playback. Follow individual apps or Windows input/output devices, including line-in/out and virtual audio routes. Select a category, Refresh, choose a source and Follow selected. This supplies loudness only; see [audio routing](docs/audio-routing.md).
- Use **Models → Try illustrated Aura rig** for the optional Stealth Striker body with articulated arms, waving, bowing, casting and a dagger draw. This preview still has a static face. You can also import an [Aura Rig 1](docs/model-standard.md) PNG layer pack or try the reference mannequin. Your selection is saved across restarts and imported packs stay in the library. Shared motions depend on compatible joints and sockets. See [illustrated rig notes](docs/illustrated-rig.md).
- Use **Connection → Copy MCP setup** for this build and profile. `bridge/AuraMCP.exe` supplies the stdio server without a Python installation. Requests still need local approval.

Project Aura is independent of OpenAI. Direct built-in ChatGPT Voice integration is **not implemented**. The beta does not control games, design CAD parts, generate complete new body rigs, or provide photorealistic/full-body action animation. The helicopter sequence is an original stylized 2D performance stage; it does not break desktop windows or launch other apps.

## Free software, voluntary support

Project Aura is being built for shared use, not the founder's personal profit. Official releases will remain free and open source: no paid editions, feature paywalls, required Aura subscriptions, microtransactions, or sales of outfits, powers and inventory items. Contributions do not buy privileged access or guaranteed feature delivery.

Optional financial support is intended only for project costs, with transparent income-and-spending reports that protect contributors' private payment details. GitHub Sponsors signup is complete and awaiting review; financial support is not yet advertised as available. This commitment does not establish charitable or tax-exempt status.

Optional third-party services may charge their own fees; integrations must disclose these before use. Locally supported features and locally saved creations must remain usable without an Aura payment or continued sponsorship. Third-party service availability and asset licenses still apply.

This is the official project's operating commitment. The MIT license remains unchanged and permits commercial reuse by independent third parties; this policy does not impose additional license restrictions on them.

## Contribute

See [Contributing](CONTRIBUTING.md), [creator item format](docs/creator-items-v1.md), [release notes and verification](docs/release-0.7.md), and [remaining work](docs/development-priorities.md). Example creator items are in `examples/creator-items/`. GitHub Sponsors is awaiting review. See [voluntary support and funding status](docs/funding.md); code, art, testing and documentation contributions are welcome now.

| Component | Purpose |
| --- | --- |
| Project Aura | Umbrella project and community |
| AuraOS | Lifecycle and local runtime |
| AuraShell | Avatar, controls, animation and performance stage |
| AuraCore | State, permissions and request handling |
| AuraBridge | Integrations with Windows, apps and future game/hardware/CAD adapters |

## Run and develop from source

Use Python 3.11+ with Tk, then:

```powershell
python -m pip install -r requirements-desktop.txt -r requirements-mcp.txt
python run_aura.py
python -m pip install -r requirements-phone.txt
python -m unittest discover -s tests -v
python tools/release_smoke.py
```

The phone dependencies support optional gateway tests in the full suite. Use `--data` with a temporary filename for isolated tests. Never commit real profile databases, credentials or private reference material. [MCP setup](docs/chatgpt.md) and [privacy](docs/release-0.7.md) explain the current boundaries.

To build Windows, install `requirements-build.txt` plus the desktop/MCP dependencies and run `python tools/build_windows.py`. To reproduce the video, install `requirements-media.txt`, generate narration with `python tools/create_tour_audio.py` on Windows, then run `python tools/export_demo.py`. Generated tour audio is already included for ordinary playback.

The portable build is unsigned and tested on the development Windows host; clean-machine and multi-monitor certification remain open. Source and original procedural assets use the [MIT license](LICENSE). Preserve [third-party notices](THIRD_PARTY_NOTICES.md).
