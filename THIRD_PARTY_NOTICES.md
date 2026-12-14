# Third-party components

## Optional bundled conversation engine

Conversation-enabled Windows builds include OpenAI Codex executables under
engine/, with the matching Apache-2.0 LICENSE and NOTICE. See
https://github.com/openai/codex for upstream source. engine/manifest.json
records the exact shipped file hashes. No account credentials, configuration
or conversation history are included. Project Aura is an independent client;
sign-in does not imply an OpenAI partnership or guarantee account eligibility.

## Generated companion models

Original Aura and Anthropomorphic Aura under `aura/assets/original-aura/` and
`aura/assets/catgirl-aura/` were generated for Alexflu with OpenAI image generation
using approved original Aura artwork. Each directory contains a SHA-256,
provenance and an MIT grant for the contributor's applicable rights. This does
not assert exclusive rights in AI-generated content. No ChatGPT application
code, proprietary Pets skill scripts or built-in pet artwork are distributed.
The GIF previews render those same licensed frames.

The optional camera source uses MediaPipe Tasks Vision 1.2.3 (Apache-2.0) and
Google's version-1 Gesture Recognizer model, downloaded by the optional installer
into the ignored vendor directory. Preserve their upstream notices if separately
redistributing these components.

## Creative character sheet

This work includes material from the System Reference Document 5.2.1 (“SRD
5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd.
The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International
License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
Aura adapts the six ability names, eighteen skill names, ability modifiers and
four-dice starting-score method. Creative progression, practice evidence,
user-spent points and room collection are original adaptations. This is not a
complete game-rules implementation; original project code remains MIT licensed.

The optional source PC phone gateway uses cryptography (Apache 2.0 / BSD) and
qrcode (BSD), installed separately with `requirements-phone.txt`. No Android
application, downloaded language model or personal pairing data is included.

Project Aura's source and original procedural avatar artwork are MIT licensed; see LICENSE.

The portable Windows desktop bundles Python and Tcl/Tk, including their standard-library components and runtime libraries. Their license notices are in `licenses/` and the bundled runtime. Python is under the Python Software Foundation license; Tcl/Tk uses its own permissive license. PyInstaller builds the executable using its GPL license with the bootloader exception, which allows distribution of non-GPL applications. Preserve these notices when redistributing the portable build.

The optional MCP adapter uses the official `mcp` Python SDK (MIT) and its transitive dependencies. They are bundled in the separate bridge/AuraMCP.exe distribution, and retain their individual licenses in licenses/. Source users install them separately. `requirements-mcp.txt` pins the SDK; `requirements-lock.txt` records the tested Windows environment including build/test tools. Review dependency licenses and advisories before changing or redistributing it.

No proprietary game characters, commercial avatar packs, OpenAI logos, or downloaded likenesses are included. Project Aura is not affiliated with or endorsed by OpenAI.

The illustrated sprite atlas and concept sheet were generated with OpenAI image generation from the user-approved original Aura direction. Reference screenshots are not redistributed. These are early animation assets, not a rigged 3D model.

The desktop now bundles Pillow (HPND license) for sprite rendering; see licenses/Pillow-LICENSE.txt and the Pillow distribution notices.

Local speech uses the Windows-installed System.Speech assembly and installed voices; these are not redistributed in the ZIP.

The optional tour includes synthetic narration rendered through an installed Windows voice and original mathematically synthesized effects. Voice engines and Windows font files are not bundled. The developer-only video exporter uses imageio-ffmpeg; no FFmpeg executable is shipped in the beta.

The tray uses pystray 0.19.5 (LGPLv3). Its exact unmodified Python sources, GPL/LGPL notices and rebuild instructions are included under licenses/pystray/. Application audio metering uses pycaw and comtypes (MIT), psutil (BSD) and six (MIT); their distribution notices are included in licenses/.
