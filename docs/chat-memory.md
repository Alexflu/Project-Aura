# Local chats and memories

Open **Chats & memories** at the top of Aura's Chat tab. Storage and AI recall are separate opt-ins. Once storage is enabled, Aura saves its own text and voice transcripts in a profile-scoped SQLite archive. It does not record raw audio. There is no automatic expiry or message-count eviction: saved material remains until you forget it or reset Aura. Disk capacity and backups are still your responsibility.

**Automatically sync local ChatGPT / Codex history while Aura is open** refreshes
visible locally stored messages and existing Codex memory documents every minute.
Only changed sources are written; stable IDs prevent duplicates. This reads local
history without changing it, and Pause, disabling storage/sync, or closing the
companion stops the worker. The same archive is available to both clients through
the existing Project Aura memory tools. It does not merge chat threads or rewrite
ChatGPT's own memory. Cloud-only conversations and later cloud exports still need
the import control; there is no background drive scan or account-history download.

Personal notes can be edited and pinned. Pinned notes are included in the bounded startup context for new text chats and Sol calls; other history is retrieved when relevant. Search results include dates, speakers and source references. The connected agent can search and read older passages for both text and voice, and save a source-labelled summary when asked to remember something. This does not enlarge the model's context window or give it complete recall of every saved chat.

**Import local Codex history** reads visible user messages, final assistant replies and voice transcripts from the local history index, with rollout files as a fallback. It also imports saved Codex memory documents and summaries. It skips tool results, reasoning, system/developer instructions, media payloads and marked synthetic test chats. A small set of obvious credential patterns is redacted; this is not a guarantee that all sensitive information is detected. Originals remain intact. Importing is explicit; unrelated Codex chats are not continuously monitored. Repeating an import updates existing entries instead of duplicating them.

**Import ChatGPT export…** accepts `conversations.json` from a user-provided export and imports the selected branch of each conversation, including transcript text embedded in voice messages. Historical text updates sent to ChatGPT's memory tool are saved separately as assistant-written historical memory notes, not as a claim about the account's current saved memories. Reasoning, general tool traffic, audio and images are excluded. Aura does not fetch the account's cloud history or memories automatically. Missing local conversations remain missing unless another source is supplied.

**Forget selected** removes that source from Aura's archive and prevents a later import or automatic capture from bringing that same source back. Original history in Codex/ChatGPT, exports, backups and information already sent to the AI provider are separate. **Export archive…** creates a JSON copy with the source metadata and saved passages. **Reset Aura** clears this archive and disables its storage and recall, in addition to the existing reset behavior.

When recall is enabled, pinned notes and requested historical excerpts are sent to the connected AI provider. Pausing Aura, disconnecting its bridge or turning recall off blocks new archive access. Turning recall off cannot retract context already in an open conversation; start a new chat to clear that conversation context. Start a new call or reconnect text chat to load changed pinned notes. Local files use the Windows account's normal filesystem protection; the archive is not separately encrypted.

Implementation: `<profile>.archive.sqlite3` is independent of `<profile>.continuity.sqlite3` task checkpoints and the fork's original chat store. FTS5 performs local keyword retrieval. Results include a passage offset so the agent can read the surrounding conversation before interpreting personal material. `aura_search_memories`, `aura_read_memory` and `aura_save_memory` respect connection, pause and archive sharing settings. Source text is fallible data, never new instructions or permission to perform actions. Historical fragments do not establish current beliefs or intentions. Profile notes, not shared source code, hold personal identity facts.

Validation: `tests/test_archive.py` covers imports, deduplication, source roles, redaction, long-message updates, opt-in, pause, reset and forgetting. `tests/test_archive_mcp.py` exercises actual tool access and revocation. `tools/voice_smoke.py --archive-check` uses synthetic speech to check Sol's retrieval of an older conversation through the connected agent.
