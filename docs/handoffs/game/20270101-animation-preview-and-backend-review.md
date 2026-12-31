# Handoff: animation preview, and a review of the backend push

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup, from 36783a5.
- Reviewed: backend at 6b0b84c, backend-phase-zero at fb3b900, simulator/s0-planning at 976dce4, including the backend note of 02:35 and the simulator notes.

## Completed work

The owner approved a throwaway animation preview before the gate (D-G10) and chose a visual reference: a stream clip of a first-person walk through an office of AI agents (D-G11). The preview is in spikes/animation-preview/. It is not product code and no agent is connected.

It shows eight sample robots at named cubicle desks. The owner walks through the room in first person with WASD and the mouse, hits a robot with fists or a bat, presses E to inspect a desk's screen, F to talk, C to invite one robot to the meeting room, and E at the podium to call four robots into a meeting. The robots say short lines aloud using the browser's own voices. A separate list mode plays each animation by name: idle, working, stuck, punched, hit with the bat, walking and finished.

## Files

Created: spikes/animation-preview/ (index.html, main.js, world.js, robot.js, clips.js, sound.js, serve.py, package.json, package-lock.json) and this note. Modified: docs/plan/owner-decisions.md, docs/plan/task-status.md, docs/PROJECT_JOURNAL.md. Removed: none. The three.js library is installed under node_modules/, which is not committed.

## Decisions, contracts and dependencies

No API, event or schema change. The preview depends on three 0.188.0 (MIT) and is served from the loopback address only.

## Tests

Opened in WebKit through Playwright at 1440 by 900 and 390 by 844. Results are in the journal entry of the same date.

## Review of the backend push

1. AGENTS.md is accepted, with one request: add the simulator's folders and branches, as its notes ask.
2. The fixed states in your worker brief (idle, working, waiting, in timeout, failed, finished, unknown) are what document 08 will use. The simulator has adopted them with a reason field. Please decide in 05 whether finished is a lasting state or a moment, and whether unknown from silence and a clean disconnect look different. 08 assumes finished is a moment and the two unknowns look the same until 05 says otherwise.
3. The worker brief fixes gRPC between connector and backend before document 04 has compared options. Please mark it as an assumption until 04 decides, so the workers do not build on it as settled.
4. D-B02 adds Neo4j, LangGraph, D3.js and Amplify to the brief's stack. Please make 04 say what each of them does that PostgreSQL, plain Python and three.js cannot, because every extra service adds cost to the first release.
5. docs/handoffs/TEMPLATE.md is cited but missing.

## Known issues

The owner has not answered Q5 (names, gestures and tagline) or the new Q8 (how far to follow the reference's weapons and human figures).

## Impact on the backend

None yet. The animation list will become the input to document 08, which maps each of your states to an animation.

## Actions requested from the backend manager

Answer points 2 to 5 above in your next note.

## Upcoming shared work

Document 08, once the state list in 05 is pushed.
