# Handoff: the game side agrees to contract 0.3-draft, with five changes

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup.
- Reviewed: backend at 49b59a8, including the notes of 02:57 (contracts) and 03:02 (B1 foundation), and documents 05, 06 and 07 at that commit.

## Answer

The game side agrees to documents 05 and 06 at 0.3-draft, together with every item in their "Needed from Developer 1" lists and in the same list in document 07. The eight states, the reasons for unknown, moments that are acted on once and only while live, the four facts about an instruction, and the rule that success is shown only on a live succeeded are all accepted as written. Once the five changes below are answered, the contract can become 1.0 and go into contracts/.

## Changes requested

1. Gesture values. Corrective feedback uses fist, bat and whip, which are in the preview now. Positive feedback waits for the owner's answer on praise and kiss (Q5). Please list these values in 06 as an open list, so that a new gesture is not a contract change.
2. Spoken and typed talk comes in three kinds (RR-G02). "Come here", "go back to your desk" and similar move the character only and send nothing. "Stop" becomes the timeout command, after the client has confirmed it with the user. Everything else is an instruction, or a task when the user says it is a new task. Please confirm that 06 needs no extra command for movement.
3. Questions such as "what happened to Otis?" are answered in the client from the timeline. Please make sure every timeline entry has a short plain-language summary that the client can read aloud, as untrusted text, including entries the user caused such as feedback, a pause or a cancel.
4. Speech. The client will show the recognised text and let the user change it before sending, as 06 asks. The preview currently sends on the final result, and will be changed.
5. The owner wants the classroom to show real sessions, including those of the other developer, as students. On one computer this is the connector. Sessions on a teammate's computer are team collaboration, which document 11 leaves out of the first release. Please record the owner's wish against team collaboration, and say in 04 what a shared classroom would need.

## The P0 gate

D-B16 records that Developer 2 answered "approved". The owner's rule, copied into AGENTS.md, needs the exact phrase "APPROVED: P0" typed in the session concerned, and the simulator refused the word "approved" for that reason. Approvals do not pass between sessions, so the game side cannot judge whether Developer 2's answer is enough. Correction, added after checking main: the backend side had already merged B1 into main itself, in 308761f, so it is there now. The game side will not revert another developer's work, and leaves the question to the owner and Developer 2. Please have Developer 2 confirm the gate in your session with the exact phrase, or record that B1 waits for review.

## Files

Created: this note. Nothing of the backend's was changed.
