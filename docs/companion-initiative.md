# Companion initiative

## Goal and current state

Aura should notice what matters during ordinary conversation and follow through:
remember a preference, adapt her outfit or a gesture, prepare for an appointment,
offer a timely nudge, occasionally make a small drawing for the user, and
eventually join the user in cooperative games. The user should not need to
convert every statement into an explicit reminder command.

This is a requested product direction, not an implemented capability. Current
source provides chat/history, shared task context, optional local wake listening,
reactive conversational gestures and approval-based appearance tools. It has no
general initiative planner, durable reminder scheduler, reliable wake-up alarm
or implemented game-playing integration.
Scheduled development tasks are a separate mechanism; they do not establish this
companion behavior.

The [private local workspace](private-workspace.md) now provides a creative/project
shelf, journal, observed provider usage, an animated studio and one creative session
at a time. Opted-in idle work uses only an installed local Ollama model, with open
exploration, personal interests and user-inspired sessions in rotation. Draft
history, user-assigned practice points and an earned studio collection support
ongoing projects. GPT remains available for explicitly started sessions.
The 25% weekly initiative target is recorded, but no subscription partition or
unattended cloud planner is enabled. The workspace is a foundation for this goal,
not evidence that the full everyday initiative planner is complete.

The current 3D model remains unfinished in the user's judgment. Refining it to a
look they are happy to hand over remains a real priority. Tests and screenshots
do not turn tolerance of the present model into visual acceptance.

## Remember what was actually said

Extract preferences and commitments from the user's messages, with source
conversation/message identifiers, the original wording, timestamp and timezone.
Preserve uncertainty. An assistant's suggestion is not a user preference.
Distinguish a real appointment from an example, quotation or hypothetical.
The appointment at 09:30 used in the design discussion was an example and must
not create an actual event or reminder.

Resolve “tomorrow” using the message's original local date, not the date an old
chat happens to be reloaded. Resolve AM/PM, travel time and other missing details
from reliable context, or ask the one question that matters. Corrections and
cancellations supersede previous observations and pending actions. Re-importing
a chat must not duplicate an event, reminder or inferred preference.

## Initiative shaped through conversation

Make everyday initiative part of Aura's normal companion behavior. The user
explicitly prefers fewer toggles and rejected a bank of per-behavior switches.
Learn preferences, habits, timing and the frequency of personal gestures through
conversation and experience. Allow a consistent, evolving character rather than
requiring the user to configure each habit or authorize each routine nudge.

“Not now,” “less often,” “keep that” and “undo that” should guide future behavior
and affect pending actions where relevant. Preserve the existing app-wide Pause,
simple undo/cancel and a small local activity history. Quiet-time preferences can
come from conversation. An explanation such as “I remembered you liked this”
should identify a real source when asked. Existing microphone, camera and
external-action permissions remain distinct from personality settings.

Separate ordinary local companion actions from external consequences. Sending
messages to other people, spending money or modifying a calendar needs its own
existing authorization. Remembering an appointment and notifying the user inside
Aura need not imply writing it to a third-party service.

## Appointment readiness

From an actual conversation commitment, prepare an event with a resolved time,
source and appropriate preparation/leave/wake steps. Use known preferences for
lead time and transport. Suggest a short things-to-bring list from the event's
actual context; mark guesses and ask about a critical unknown rather than
inventing documents, medication or appointment details.

Persist scheduled steps and delivery/acknowledgment state across restarts. A
user acknowledgment can stop repeated nudges. Lack of acknowledgment does not
prove the user is asleep. Desktop activity, microphone/camera state and presence
are different signals, and none should be invented.

Time-critical alarms need an explicitly tested OS delivery/wake route, audible
output selection, restart recovery and clear behavior when the PC is asleep or
off. A normal in-app timer is insufficient evidence that Aura can wake the user.
Use the app's supported scheduling integration when available; do not silently
install recurring Windows helpers as a shortcut.

## Outfit and animation initiative

Connect grounded preferences to available outfit pieces, colors and movements.
Use the existing rig and garment contracts. Simple choices from an allowed
wardrobe can be autonomous within the shared companion direction. New geometry or animations
need an isolated variant, meaningful mesh/rig checks and a reversible selection.
The baseline still needs the user's visual acceptance before a broad handoff.

Record why a variant was chosen. A phrase such as “I like the shorter hair” should
guide future experiments; it does not authorize unrelated body changes. Learn
from “keep this,” “undo that,” and narrower corrections. Avoid repeated variants
that ignore a preference the user already made clear.

## Small personal gestures

Occasional notes or a flower doodle can be self-initiated inside Aura, with timing
and frequency shaped by conversation, quiet time and feedback. Give them variety and personal context;
do not turn them into repetitive scheduled filler. Keep delivered artifacts
available in local history. The gesture should not claim that a generated item
already existed, that an outside message was sent, or that Aura observed the
user through a device that was not active.

## Playing games together

Cooperative play is an explicit long-term companion goal: understand what is
happening in a supported game, communicate and coordinate with the user, take
actions as a player, and learn the user's play style through shared sessions.
Aura's developing personality and preferences should carry into that interaction.

Implement one game and one useful cooperative interaction first. Establish a
reliable observation/action/result loop, then broaden it through actual shared
play tests. Game integrations need their own supported inputs and validation;
the current desktop avatar and computer-access tools do not establish working
game play. Preserve a simple pause/stop route during play. No particular game
integration or delivery date is claimed by this design.

## First implementation slice

Build an appointment-readiness loop from current-chat messages to a local,
source-linked plan and an in-app notification. Keep the natural-language
extraction, durable event/action store and delivery adapter distinct so each can
be tested with a fake clock and disposable profile. Add the other initiative
categories through the same grounded observation/action mechanism.

Acceptance fixtures must include an actual event without “remind me,” a
hypothetical 09:30 example that creates nothing, a corrected time, cancellation,
duplicate history import, delayed voice transcription, midnight/relative dates,
daylight-saving changes, quiet hours, pause and restart recovery. Verify visible
notification delivery separately. Add and validate OS alarms before claiming
wake-up capability. Do not create an event from the user's illustrative examples.
Test conversational corrections and frequency changes without requiring a
per-behavior settings panel.
