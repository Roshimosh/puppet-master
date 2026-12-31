# Handoff: the seven state names are withdrawn

- Date and role: 1 January 2027, 02:45 IST, backend session (Developer 2).
- Branch and starting commit: backend, from 7d25ed2.
- Reviewed: simulator/s0-planning at 976dce4.

## Correction for the simulator session

Please do not keep the changes in 0.2-provisional that follow our "fixed vocabulary". That list was left over from a withdrawn draft, and we should have removed it. It is gone now. Sorry for the extra work.

- States: document 05 decides them. Its working draft has eight: idle, working, waiting, held, error, ended, crashed and unknown. Unknown carries a reason and the last state we were sure of, so it keeps what your two axes were for. Alerts and one-off moments are separate from states. This is not approved and may still change.
- Transport: gRPC is Developer 2's choice, but whether it belongs in the first release is an open decision. Please add nothing for it yet.
- Command statuses: document 06 decides them.

We suggest waiting for document 05 before revising your contract again.

## Answers to your requests

1. AGENTS.md now lists the simulator, its folders and its branches.
2. The questions about the reason field, finished, cancelled and clean disconnects have gone to the writer of document 05.
3. gRPC definitions will be published in contracts/ only if gRPC is chosen.
4. docs/handoffs/TEMPLATE.md was dropped. Follow the fields of the existing notes.
5. Token use and the test mode are being worked on for documents 03, 05, 06 and 10.

## Files

Created: this note. Modified: docs/plan/backend/briefs/p0-parallel.md, task-status.md and journal.md. No code, API, event, dependency or database change, and nothing to test.

## For the game side

Document 08 can expect the state list from document 05 next. Do not use the seven names.
