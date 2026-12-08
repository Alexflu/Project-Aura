# Windows setup

Choose a route before downloading build tools. Aura runs on your own PC; this
instruction pack is not a hosted companion or an application installer.

| Route | What you get | Requirements |
| --- | --- | --- |
| Portable beta | Illustrated 2D avatar, appearance controls, local speech and optional MCP | Windows x64; extract the entire official ZIP. Python is bundled. |
| Source Studio | Editable Python desktop and tests; no Unreal required | Git, Python with Tk, desktop/MCP dependencies |
| Experimental 3D source | Transparent 3D desktop and current character work | Source requirements, Unreal 5.6, C++ tools and locally assembled/licensed assets |
| Built-in source chat/voice | Conversation UI and configured online voice service | Compiled codexAura fork and supported sign-in/service access; Studio chat does not require Unreal |

## Portable beta

1. Open [official releases](https://github.com/Alexflu/Project-Aura/releases).
   The verified published Windows route is **v0.7.0-beta.10**, a prerelease.
   GitHub's latest-stable endpoint may return 404 when releases are prereleases.
2. Download the Windows x64 ZIP and its matching `.zip.sha256`. Compare
   `Get-FileHash -Algorithm SHA256 <zip-path>` with that checksum before opening.
   The build is unsigned; matching a published hash checks download integrity.
3. Extract the complete archive into a folder you choose. Keep ProjectAura.exe,
   _internal, bridge, docs, examples and licences together. Do not run the
   executable from inside the ZIP or overwrite a running installation.
4. Open ProjectAura.exe. Use **Controls → Menu → Studio** if Studio is hidden.
   Use Appearance for a first look and Presence for local Windows speech.
   The optional illustrated rig has its own current limitations.
5. Exit through **Menu → Quit**. Reopen to check that your preferences persisted.

The portable app needs neither Python nor Unreal installed. The optional setup
checker in this skill is a Python script; using that checker is separate from
running the bundled app. Internet is needed for downloads, update checks and
configured online services. Local speech is not a cloud conversation.

For optional AI tools, start Aura, enable Connection, and use **Copy MCP setup**.
The portable bridge is `bridge/AuraMCP.exe`; keep its own _internal folder.
Use the exact profile path Aura copies. A local client needs stdio support.
Appearance and performance proposals wait for local review. A cloud client does
not gain access to a PC's stdio process just by receiving the configuration text.
The verified beta.10 bridge exposes six base tools for status, proposals and
request results. Newer source memory and desktop-access tools are separate
additions; discover the actual tool list for the installed build.

## Source Studio and contributors

Follow [contributor setup](contributor-quickstart.md). Python Studio and most
source tests do not require Unreal.
Install requirements in a virtual environment rather than changing system Python.
Use disposable profiles for tests; never copy a maintainer's personal database.

Current source includes animated models, sprite import, tray controls and a
private creative workspace beyond the published beta.10 ZIP. Installing this
instruction pack does not update a portable executable. Check the installed
build and available controls before promising a feature.

## Experimental 3D and direct conversation

Read [3D bring-up](https://github.com/Alexflu/Project-Aura/blob/main/docs/skeleton-zero.md)
and [direct chat](https://github.com/Alexflu/Project-Aura/blob/main/docs/direct-chat.md)
before choosing this route. Unreal 5.6, supported Windows C++ build tools, prepared
template content and an assembled MetaHuman are separate local prerequisites.
Epic/MetaHuman content is not supplied in this ZIP or relicensed as MIT. The
current custom character is still undergoing visual refinement.

The desktop launcher discovers Unreal through Epic's installation manifest or
AURA_UNREAL_ROOT. Built-in source chat uses a separately compiled codexAura
executable; AURA_CODEX_EXE can point to that build. The source's configured
sign-in/voice route remains subject to that service's availability and limits.
The portable 2D beta does not acquire these features by installing this skill.

## Troubleshooting

- Missing files: re-extract the whole ZIP to a new folder and keep the old copy.
- Missing Python packages: use the same virtual-environment Python for install,
  checks and launch. The bundled portable app does not use this environment.
- MCP disconnected: verify the copied command/profile and keep Aura running;
  local Connection and Pause settings still apply.
- Unreal or MetaHuman missing: use Studio while completing local asset setup.
- Include the route, Windows/Python/app versions and failing setup-check result
  in a bug report. Exclude private profiles, credentials and screen contents.
