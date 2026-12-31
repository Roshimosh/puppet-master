# Handoff: robots answer questions in the preview

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup, from the plain-speech commit.
- Completed work: the owner asked "what happened to Otis?" and the robot replied "I'll what happened", because every unrecognised sentence was saved as an instruction. Questions are now recognised and answered from what the preview observed: hits, being stuck, finished tasks, where a robot is, and who is stuck, free or working. A robot can answer about another robot. Questions are never saved.
- Files: spikes/animation-preview/main.js, docs/plan/owner-decisions.md (RR-G02 extended) and this note.
- API, event or schema changes, dependencies: none.
- Tests: eight questions in WebKit gave the expected answers and saved nothing. The earlier nine commands still pass. No console errors.
- Impact on the backend: answering "what happened to this agent" needs a recent event history per agent with plain descriptions. Please make sure document 05 or 09 keeps one that the client can read, including events the user caused, such as feedback or a pause.
- Actions required: as above.
