---
name: project-aura
description: Set up Project Aura on Windows, personalize its models and local workspace, or pair the Android voice preview with an existing desktop conversation. Use for Project Aura installation and troubleshooting; distinguish the portable desktop app, source phone preview and separate Unreal prototype.
---

# Project Aura

Help the user run and personalize Aura on their own Windows PC. This package
contains setup instructions, worked examples and a read-only setup checker.
Download the application separately from the official repository:
https://github.com/Alexflu/Project-Aura

Read [Windows setup](references/windows-setup.md) for the selected route and
[worked examples](references/worked-examples.md) when trying a first task.
For code, art or testing contributions, use
[contributor setup](references/contributor-quickstart.md).
For animated models, use [Pets model import](references/pets-as-models.md).
For offline projects and tracking, use [private workspace](references/private-workspace.md).
For the Android voice preview, use [phone setup](references/android-companion.md).

## Choose the installed product

- **Portable Windows beta:** the downloadable illustrated 2D companion. Extract
  the entire ZIP and launch ProjectAura.exe. Python is bundled. Local speech,
  appearance controls and an optional stdio MCP bridge are the baseline.
- **Contributor source:** Python Studio runs without Unreal. The newer 3D
  desktop requires local Unreal/MetaHuman assets. Built-in source text/voice
  conversation requires a compiled codexAura fork and configured service access;
  Studio chat does not need Unreal. The skill includes none of these engines,
  assets, language models or accounts.
- **Android phone preview:** a paired audio client for the current source desktop
  chat. Requires Android 11+, an awake PC on the same LAN and the configured
  codexAura engine. PC Ethernet and phone Wi-Fi are compatible. It is not a
  standalone or away-from-home assistant, and installing the APK does not upgrade
  a portable Windows build.

Inspect the installed version and its documentation before promising a feature.
3D appearance and animation remain works in progress. A source-only feature is
not established by installing the portable beta. Release tags may be prereleases;
use the release list rather than assuming GitHub's latest-stable endpoint exists.

## Animated models and private creativity

Current source includes Original Aura, Anthropomorphic Aura, sprite imports and
a creative studio. Preserve the user's selection and existing models. Run the
repository's `tools/create_sprite_pack.py` against the user's exported sheet,
then import its validated `model.json`. Never overwrite built-in art to install
a custom model or invent an artwork license. The Pets creation skill remains a
separate authoring tool; use its own validation and supported export route.

Honor the user's working and backup drives. Enable storage, connected sharing,
usage tracking and idle creativity only within the requested scope. Verify a
local model can generate and save a draft before enabling idle sessions. Keep
free exploration alongside stated preferences; appearance seeds are editable
aesthetics, not assessments of personality or sensitive traits. No automatic
cloud fallback is permitted. The 25% target is advisory until the installed
version enforces it. Local inference is not ChatGPT subscription usage. Skill
points guide practice, and AuraCoin is a local collection counter.

## Set up and verify

Check Windows and the chosen folder before installing anything. Run the bundled
checker with an explicit repository or portable folder; it does not launch Aura
or open a personal profile. Follow the matching setup reference for downloads,
dependencies and first launch. Keep an existing installation until the new copy
has been checked. An unavailable download or missing locally licensed asset is
a setup blocker to report, not a reason to substitute an unverified executable.

For MCP, use **Connection → Copy MCP setup** from the running Aura instance so
the executable and profile match. A local client needs stdio support; hosted
clients need their own supported way to reach a local tool. Preserve unrelated
client servers and user settings. Read aura_status first, submit the requested
proposal, and check aura_request_status. Pending local review is not completion.

Source versions with task-memory tools support opt-in checkpoints when enabled
and shared; inspect the installed bridge's tool list before using them. They do
not authorize general unattended development. Opt-in idle creativity is a
separate local feature with cooldowns, daily limits, Pause and activity guards.
Network access belongs to
downloads or configured AI services; local speech and saved preferences do not
require an Aura subscription. Explain additional service requirements before use.

For phone continuity, use the selected existing desktop conversation and wait
for any reply to finish saving. Do not create a chat or search other threads as a
substitute. Test with a fresh phrase sent to that desktop conversation, then ask
for it on the phone. Capture the failing stage before resets or reinstalls.
Respect microphone consent, desktop Pause and pairing revocation. Locked-screen,
incoming-call recovery and long-idle reliability remain separate checks; a single
successful call does not establish always-on availability.

## Scope

Use local user approval for appearance/performance/launch proposals. Setting up
the companion does not authorize unattended screen control, microphone/camera
capture, publishing, purchases, or changes to other applications. Personal
profiles and credentials remain local and out of contributions. Original project
code uses the included MIT licence; locally installed Epic/MetaHuman assets keep
their own licence and are not included in this ZIP.
