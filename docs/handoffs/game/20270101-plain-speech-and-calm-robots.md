# Handoff: plain speech and calmer robots in the preview

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup, from the review of document 11.
- Completed work: robots no longer loop a celebration or spin their chairs. A celebration plays once, when a robot finishes something it was given. Talking now understands everyday sentences: stop, come here, go back to your desk, this is your new task, what are you doing, thanks, good job. A sentence that starts with a name, or with "everyone", reaches robots that are not next to the player. A new task renames the robot's desk sign and is saved. Other sentences are saved as instructions.
- Files: spikes/animation-preview/main.js, world.js, clips.js, docs/plan/owner-decisions.md (RR-G01, RR-G02) and this note.
- Architectural decisions, API, event or schema changes, dependencies: none. This is still a spike with no agent connected.
- Tests: in WebKit, nine spoken-style sentences each gave the expected action and reply, including "everyone, come here", "everyone, stop" and "everyone, go back to your desk". No console errors.
- Impact on the backend: RR-G02 means talk messages come in three kinds: immediate actions (stop, come here), task changes, and instructions to keep. Document 06 should say which of them reach the agent and how. "Stop" on a real agent is the brief's Timeout, with the limits in your integrations note.
- Actions required: please include the three kinds in document 06.
- Upcoming shared work: document 08 when 05 is pushed.
