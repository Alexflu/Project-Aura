# Agensi instruction pack

[Project Aura — Windows Desktop Companion](https://www.agensi.io/skills/project-aura-windows-desktop-companion) is the existing free listing. Version **1.2.0** was verified live on **2026-12-14**. The **1.3.0 instruction package** adds Android pairing, selected-conversation continuity, first-call testing and explicit reliability limits. It was uploaded and submitted on that date. Agensi confirmed the listing text is live and the new file awaits its security scan and review; version 1.2.0 stays available meanwhile. This package version does not change the application version.

Version 1.3.0 ZIP SHA-256: `1bd1eecb82408f6ba197cf8bfd64d4b51025fd96bdf65fe411edaadd6f8ef274`.

## Listing summary

Set up a free Windows companion, personalize animated models and a local creative studio, or pair the Android voice preview with your existing PC conversation.

## Listing description

Give your Windows desktop an expressive companion and a private place for its creative projects. This free instruction pack guides a compatible AI agent through Project Aura setup, model selection, custom sprite import, optional local AI tools and the Android voice preview.

Current source includes Original Aura and Anthropomorphic Aura. The Pets guide shows how to request a character from a reference, export its validated sheet and import it as a separate Aura model while keeping your existing choices. Artwork plays locally in Aura; a Pets account is not required for playback.

The private workspace keeps drafts, projects and observed usage on your chosen drive. With an installed local Ollama model, opt-in idle sessions can explore ideas or improve earlier work, including ideas beyond your supplied interests. The guide explains storage, sharing choices, quiet intervals, daily limits, Pause, character skills and the little studio. The 25% allowance is an advisory target; local inference does not consume a ChatGPT subscription quota. AuraCoin is a local collection counter with no monetary value.

Windows beta.11 includes the animated companions and local studio. The optional Android preview continues the conversation selected on an awake PC on the same local network; PC Ethernet and phone Wi-Fi work together. It needs Android 11+, the current source phone gateway and a separately compiled, configured codexAura engine. The guide covers secure pairing, wake listening, microphone controls, revocation and a fresh-phrase continuity test. Locked-screen, incoming-call and long-idle recovery need further testing. It is not a standalone or away-from-home assistant.

The ZIP contains instructions, six reference guides, a read-only checker and an isolated example. Download Aura separately. The portable Windows beta bundles Python; the phone preview needs source setup with Python and dependencies. A local model, service account, compiled chat engine or Unreal assets are separate requirements for their optional features. This pack does not include the application, the Pets skill, language-model weights or a hosted service.

Official project, download and license links are included in the package. Project Aura remains free and open source, with no required Aura subscription.

## Requirements and limitations

- Windows x64; the portable beta bundles Python.
- Current source features: Python with Tk and documented dependencies.
- Pets authoring: a client with the creation skill; supported export required.
- Offline creation: a separately installed local Ollama runtime and model.
- Optional MCP: a supported local connection; instructions alone cannot access a PC.
- Experimental 3D: separate Unreal tools and locally licensed assets.
- Android preview: Android 11+, current source gateway, compiled codexAura, own service access and an awake PC on the same reachable LAN.

Do not claim source features ship in the existing portable ZIP. The checker inspects setup, not hardware compatibility. Keep the listing free and preserve account/payment settings. The editor previously rejected external links in listing prose; official links remain inside the package.

## Rebuild and verify

Run `python tools/build_agensi_skill.py`. Output: `artifacts/agensi/ProjectAura-agensi-skill-1.3.0.zip`, with a SHA-256 sidecar. The deterministic ZIP contains twelve files including `manifest.json`, third-party attribution and a root `SKILL.md`. The manifest hashes each payload file. The authoring folder alone is not the distribution artifact.

Run `python -m unittest tests.test_setup_packaging` to verify reproducibility, payload membership and internal links. After upload, read back the saved package/version and public text.
