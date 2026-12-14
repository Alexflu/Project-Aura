# Project Aura — shared development context

Updated 2026-12-08. Read this entry point before planning or implementing work. GitHub main is the shared source of truth; use feature branches and reviewable changes for implementation. This file supplements, not replaces, existing technical documentation.

Phone preview update, 2026-12-14: Android source and selected-conversation handoff
are documented in [phone setup](docs/android-companion.md). The phone uses the
desktop's existing RPC connection and waits for saved reply completion; never
substitute a new chat or history search. The Windows portable download remains
beta.11. Agensi instruction package 1.3.0 includes the phone guide. A physical call
and fresh-phrase check passed on one Android 11 handset; locked-screen, incoming
call, reboot and long-idle recovery remain unverified. Preserve these distinctions
when helping new testers.

## Vision and direction
Build an original, free and open-source Windows AI companion with expressive embodiment, consented awareness, persistent context, proactive initiative, and evidence-based disagreement rather than automatic agreement. Fictional companions are behavioral inspiration, not assets or identities to copy. Do not claim consciousness. Prefer local processing for routine interaction, with optional explicitly authorized cloud reasoning and transparent costs. No new paid dependencies required for initial experiments.

## Current verified documentation
- [Roadmap](docs/roadmap.md): existing 2D beta and working experimental 3D desktop prototype; conversation and desktop integration remain priorities.
- [Architecture](docs/architecture.md): AuraCore, AuraBridge, AuraShell, AuraOS; existing approval queue and separate Unreal semantic receiver.
- [Development priorities](docs/development-priorities.md), [Skeleton Zero](docs/skeleton-zero.md), [behavior protocol](docs/behavior-protocol.md), [testing](docs/testing.md).
- [3D facial and movement work](https://github.com/Alexflu/Project-Aura/issues/13).
These are repository-reported capabilities, not newly executed tests.

## Current source additions
Source includes Original Aura and Anthropomorphic Aura sprite models, custom
sprite imports, tray controls, a private workspace, observed usage tracking and
opt-in local idle creativity. See [model import](docs/pets-as-models.md) and
[private workspace](docs/private-workspace.md). Windows beta.11 packages these
features. The 25% allowance remains advisory; idle work has no automatic cloud
fallback. Keep personal profiles, private names and drafts out of publication.

## Proposed next experiments
1. Extend the implemented local Ollama adapter: measure latency, VRAM and coexistence with avatar rendering. Keep cloud sessions separately user-invited; no automatic paid calls by default.
2. Phoenix behavioral loop: bounded event-driven perception, reflection, initiative decision, expression and feedback. Begin with synthetic events and existing avatar; quiet hours, cooldown, pause and resource budgets. Permit no-op decisions. Test relevant unsolicited suggestions and reasoned disagreement without forced contrarianism.
3. Local desktop access: expand existing approved adapters one reversible operation at a time; explicit scopes, receipts, cancellation, no unrestricted shell or admin access. Keep capture opt-in and local by default.
4. Continue conversation, voice and 3D embodiment alongside these experiments; reuse semantic controls and existing rig rather than blocking all progress on animation polish.

## Coordination protocol
ChatGPT discussions and research, Codex implementation, Work investigations and recurring research should consult this file and linked docs when repository access is available. Record durable decisions, source links, status, unresolved questions and test evidence in the relevant docs or GitHub issues; link changes in handoffs. Keep private conversation data, credentials and personal memory out of the public repository. Before changing priorities, reconcile with roadmap and owner decisions. Distinguish proposed, implemented and tested. At the end of each task report changed files, tests, blockers and next action. Do not assume automatic synchronization between ChatGPT surfaces or local checkout.
