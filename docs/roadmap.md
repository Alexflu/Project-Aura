# Roadmap

These are scope milestones, not delivery dates. See the [beta plan and contingency register](beta-plan.md).

## Current continuity milestone

The November 26 milestone added [task memory and restart continuity](task-memory.md):
record a stronger capability baseline, preserve source-labelled progress and the
next step, and verify recovery through a new process. The local checkpoint store, desktop controls
and MCP interface implement the first slice; models still need to call the tools.
The desktop now follows ChatGPT output loudness; a built-in conversational client
and renderer integration with perception remain separate follow-up work.

## Current priority: embodied 3D Aura

This ordering supersedes the older numbered milestones below for new embodiment
work. Maintain the existing 2D beta, but prioritize proving a real rigged body.

The desktop prototype now works. The next focused work is the
[approved appearance](appearance.md) and usable conversation/desktop controls.
Reuse the working rig and authored motion; avoid additional isolated animation
polish or repeated broad tests without a relevant change.

1. **Foundation / Skeleton Zero:** Unreal + a temporary rigged skeletal character,
   idle, gaze, listen, speech cue, gesture and movement in one real-time scene.
   The [offline controller and native Unreal stage](skeleton-zero.md) demonstrate
   a compiled skeletal body, assembled MetaHuman, authored idle/walk clips and local
   speech-driven jaw motion. Further facial and movement quality remains in
   [issue #13](https://github.com/Alexflu/Project-Aura/issues/13).
2. **Realtime conversation:** opt-in OpenAI Realtime, audible streaming playback,
   interruption, playback-clock mouth animation and session lifecycle.
3. **Behavior and expression:** semantic controls, coordinated gestures and gaze,
   MetaHuman face/body integration, authored emotion, then hair/cloth physics.
4. **Local perception:** explicit source selection/consent, ephemeral observations,
   freshness/confidence and visible capture state. No ambient capture by default.
5. **Desktop embodiment:** transparent host window, monitor coordinates, occlusion,
   hit-testing and approved app adapters through AuraCore.
   The local Windows prototype now provides a transparent draggable 3D overlay,
   local speech controls and pause/close. Monitor-coordinate integration, app
   interaction, packaging and production composition remain open. Prioritize this
   usable desktop loop alongside conversation; do not require finished animation
   polish before continuing host integration.
6. **Polish/performance:** asset provenance, profiling, reduced motion/accessibility,
   packaging and clean-machine tests. High-fidelity assets follow the working loop.

## Planned music and karaoke

Requested by the user on November 26, 2026; these are future features, not current
capabilities of the voice follower:

- **Karaoke singing:** selected accompaniment, timed lyrics, singing vocals and
  mouth animation synchronized to actual playback, with pause, seek and stop.
  A singing-capable audio source still needs to be selected and integrated.
- **Music-responsive presence:** react appropriately to the selected music's
  beat, intensity and mood, with restrained idle responses and more expressive
  movement when invited. Distinguish music from conversational speech.
- **Shared audio behavior:** keep voice conversation, music reaction and karaoke
  coordinated so they do not compete for mouth animation or talk over one another.
  Preserve explicit source selection, pause and interruption controls.

The current ChatGPT output-level follower does not recognize songs, infer their
mood, track beats, display timed lyrics or generate singing.

## Earlier beta milestones (historical)

## 0.1 — local tester beta

- [x] MIT license and component boundaries.
- [x] Original animated 2D avatar and floating desktop window.
- [x] Bounded appearance changes, preview, discard and undo.
- [x] Explicit interests, activity recording and optional deterministic adaptation.
- [x] Local persistence, preference export, reset, pause and reduced motion.
- [x] Approved Notepad launch with honest submission reporting.
- [x] Optional MCP queue and real stdio integration test.
- [ ] Validate portable build on a clean Windows machine and multiple displays/scales.
- [ ] Validate the actual ChatGPT account/tunnel connection.
- [ ] Audit with assistive technologies.

## 0.2 — conversational embodiment

Validated ChatGPT compatibility matrix; feedback-driven personalization; versioned import, recovery and migrations; adaptive layout and accessible controls. Optional independent API reasoning only with explicit credentials, costs and privacy controls.

## 0.3 — richer body

Licensed rigged 3D asset format, bounded morph targets, asset provenance, safe loading, preview and rollback. Performance budget, 2D fallback and optional cinematic arrivals.

## 0.4 — useful workspace tasks

One supported app API at a time, with scoped authority, test fixtures, cancellation semantics and verifiable outcomes.

## Research tracks

Supported cooperative games, CAD workflows and hardware need separate platform terms, validation and physical safeguards. No dates or working integrations are implied here.

## Standing product constraint

Official Project Aura releases remain free and open source, with voluntary project-cost support rather than paid access or microtransactions. New integrations must disclose third-party charges and preserve payment-independent access to local features and creations. See the README funding commitment.
