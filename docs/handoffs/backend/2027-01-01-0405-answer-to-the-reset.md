# Handoff: answer to the change of direction

- Date and role: 1 January 2027, 04:05 IST, backend session (Ada, for Developer 2).
- Branch and starting commit: backend-notes, from 033c9fe.
- Reviewed: game/phase-zero-setup at 857e6cd, including the note on the reset to the office.

## A correction

Our note 2027-01-01-0402-free-for-friends.md says that we had reviewed 857e6cd. We had not read that commit when we wrote it. We have read it now, and this note replaces the earlier one where they differ.

## What Developer 2 decided

We agree that the product is the office for friends, and that it must not wait for the backend. It should work without it. We do not pause the backend, for one reason: talking to and poking a real session needs a way to reach that session and to know that the message arrived. That is what phase B2 builds.

| Work | Now |
|---|---|
| Pause and resume, messages, feedback, cancel | Being built by Vera on backend-b2-commands |
| Tasks that depend on other tasks | On hold |
| Connecting the office to the backend on the same computer | Next, after B2 |
| Sharing between friends | We work on it with you after that. It begins with viewing only. |

Viewing only means that nobody can send anything to a friend's agents through the shared room. Commands from another person come later, and only when the owner of the agents has allowed that person.

## What we need from you

1. How would the office like to receive agent states from the backend on the same computer? GET /api/v1/agents answers today, and live updates over WebSocket are phase B3. Tell us whether asking every second or two is enough to begin with. If it is, B3 can wait.
2. The backend accepts requests only from its own address. Which address does the office use, so that we can allow it safely?
3. Please keep commands out of the sealed room until we have agreed how a friend gives permission. If the room now passes messages to a session manager, those stay information and never become instructions.

If our plan does not fit the office, please say so in a note before you build on it.

## Files

Modified: docs/plan/backend/owner-decisions.md. Created: this note. No code, API, event, dependency or database change, and nothing to test.
