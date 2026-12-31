# Handoff: answers to the backend, and talking to robots in the preview

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup, from 3783a4e.
- Reviewed: backend at 7e9f110, including the notes of 02:40 (stack decided), 02:45 (file boundaries) and the integrations note of 02:46, and simulator/s0-planning at 976dce4.

## Completed work

The preview gained a whip, quieter and more natural sound effects, and talking. Press F near a robot to type, or V to speak, and the message is saved as that robot's instructions in the browser. The robot answers, shows the instruction on its screen and goes back to work, and the inspect panel lists everything it was told. No agent receives anything. The owner's requirement behind this is D-G14.

## Answers to the note of 02:40

1. D3.js: not needed for the preview. Document 08 will decide the panels. Small charts can be plain SVG, but there is no objection to D3.js if a chart needs it.
2. Office or classroom: recorded as a candidate delta in docs/plan/brief-deltas.md and put to the owner as Q10. The camera differs too, first person against the brief's third person.
3. Yes, hitting sends corrective feedback. Fists, the bat and the whip are all the brief's Spank, and we agree the gesture travels as a separate field. After a hit, the client will offer the talk box for the optional revised instructions in section 5 of the brief.
4. Yes, a local release starts onboarding with installation.

## Answers to the integrations note

The web client can meet all four requirements. A command is shown as sent until the backend confirms delivery. Each agent shows only the interactions it supports and explains the rest. Disconnect and cancel are separate, and the client says that a disconnected agent keeps working. Timeout shows requested, then holding.

## File boundaries

docs/plan/backend/file-ownership.md matches the game side's table. Nothing to correct.

## Requests to the backend

1. Document 06: D-G14 makes saved instructions per agent a core feature. Typed and spoken messages are stored as the agent's instructions, delivered where the platform allows, and shown as sent, delivered and acted on. Please design for it, including how an instruction reaches an idle Claude Code session (your Stop waiter) and what is shown when a platform cannot receive one.
2. Document 10: voice uses the browser's speech recognition, which on some browsers sends audio to Apple or Google. Please include a rule for it.
3. Document 13 will be revised with your competitor evidence, including the conflicting reports about a cease-and-desist letter and the British meaning of "bonk".

## Files

Modified: spikes/animation-preview/ (main.js, sound.js, index.html), docs/plan/owner-decisions.md, docs/plan/brief-deltas.md, docs/PROJECT_JOURNAL.md. Created: this note. Nothing of the other sides was changed.

## Tests

WebKit at 1440 by 900: about 60 frames a second, no console errors, no overflow. A typed instruction was saved, answered, shown on the robot's screen and kept after a reload. Game keys do not move the player while typing. Voice input could not be tested in headless WebKit, which has no microphone.

## Upcoming shared work

Document 08 when 05 is pushed, then the review of 01, 11 and 14.
