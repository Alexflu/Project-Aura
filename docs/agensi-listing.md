# Agensi instruction pack

[Project Aura — Windows Desktop Companion](https://www.agensi.io/skills/project-aura-windows-desktop-companion) is the existing free listing. Its updated public description was verified on **2026-12-08**. The **1.2.0 instruction package** adds Pets model import, private offline workspaces and bounded local creativity. It was uploaded and submitted on that date; the creator dashboard confirms **Pending Review**, with **1.1.0 still serving users** until Agensi approves the update. This package version does not change the application version.

Submitted ZIP SHA-256: `f90e97c1e4426b76b2bffad594004b1b385ca58331bac95c9722ee36db7e8633`.

## Listing summary

Set up a free Windows companion, import animated Pets models, and create a private offline studio with local creative projects and usage tracking.

## Listing description

Give your Windows desktop an expressive companion and a private place for its little creative projects. This free instruction pack guides a compatible AI agent through Project Aura setup, model selection, custom sprite import and optional local AI tools.

Current source includes Original Aura and Anthropomorphic Aura. The Pets guide shows how to request a character from a reference, export its validated sheet and import it as a separate Aura model while keeping your existing choices. Artwork plays locally in Aura; a Pets account is not required for playback.

The private workspace keeps drafts, projects and observed usage on your chosen drive. With an installed local Ollama model, opt-in idle sessions can explore ideas or improve earlier work, including ideas beyond your supplied interests. The guide explains storage, sharing choices, quiet intervals, daily limits, Pause, character skills and the little studio. The 25% allowance is an advisory target; local inference does not consume a ChatGPT subscription quota. AuraCoin is a local collection counter with no monetary value.

The ZIP contains instructions, five reference guides, a read-only checker and an isolated example. Download Aura separately. The older portable Windows beta bundles Python; these newer features require the current source setup with Python and dependencies. A local model, cloud account, compiled chat engine or Unreal assets are separate optional requirements. This pack does not include the application, the Pets skill, language-model weights or a hosted service.

Official project, download and license links are included in the package. Project Aura remains free and open source, with no required Aura subscription.

## Requirements and limitations

- Windows x64; the portable beta bundles Python.
- Current source features: Python with Tk and documented dependencies.
- Pets authoring: a client with the creation skill; supported export required.
- Offline creation: a separately installed local Ollama runtime and model.
- Optional MCP: a supported local connection; instructions alone cannot access a PC.
- Experimental 3D: separate Unreal tools and locally licensed assets.

Do not claim source features ship in the existing portable ZIP. The checker inspects setup, not hardware compatibility. Keep the listing free and preserve account/payment settings. The editor previously rejected external links in listing prose; official links remain inside the package.

## Rebuild and verify

Run `python tools/build_agensi_skill.py`. Output: `artifacts/agensi/ProjectAura-agensi-skill-1.2.0.zip`, with a SHA-256 sidecar. The deterministic ZIP contains eleven files including `manifest.json`, third-party attribution and a root `SKILL.md`. The manifest hashes each payload file. The authoring folder alone is not the distribution artifact.

Run `python -m unittest tests.test_setup_packaging` to verify reproducibility, payload membership and internal links. After upload, read back the saved package/version and public text.
