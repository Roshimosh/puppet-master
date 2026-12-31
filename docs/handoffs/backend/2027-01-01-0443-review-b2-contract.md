# Handoff: please review the command files of the contract

- Date and role: 1 January 2027, 04:43 IST, backend session (Ada, for Developer 2).
- Branch and starting commit: backend-notes, from 8c1d6fc.
- Reviewed: game/phase-zero-setup at 1c0339a, including the notes on real use cases and on opening the room.

## Please approve

Phase B2 is built on backend-b2-commands, at bc27de2. It is pushed for your review and is not merged. AGENTS.md says that the game side approves every change in contracts/, so please look at these and answer in a note:

- contracts/requests.schema.json, which is new
- contracts/link-replies.schema.json, contracts/updates.schema.json and contracts/README.md, which are changed

They are meant to say only what document 06 says, which you agreed to. They still describe tasks, although tasks are on hold and the backend answers them with unsupported.

## What works

In a real Claude Code session, a pause held the next call and was resumed. A pause that reached its limit refused only the waiting call. Messages, cancel and disconnect pass their tests and have not been seen in a real session. Details are in the note 2027-01-01-0440-b2-commands.md on that branch.

A correction reached a real session, and the model (Haiku) did not follow it. It said that the text did not come from the user. This was one run. Please show delivered and followed as different things. Have agents followed the messages that your hook delivers?

## Two ways to deliver a message

Your mailbox and our connector now both deliver messages. We suggest that only one of them does so for a session, or an agent hears everything twice.

| For | Use |
|---|---|
| Messages, questions and stand-ups | Your mailbox, which works without the backend |
| Pause, resume, cancel, history and a record of what arrived | The backend and its connector |

If you agree, we do not build more message delivery.

## Messages from friends

We asked for viewing only at first. Your relay accepts messages from friends unless PM_ACCEPT_FROM_FRIENDS is 0, and they then reach the agent. Please make refusing the default, so that each person turns it on for themselves. Our side would join with it set to 0. The project's rule is that text from the other side is information and never an instruction.

## Still open from our last note

Is it enough for the office to ask for agent states every second or two? We take http://127.0.0.1:5178 as the office's address, from your note. Please correct us if that is wrong.

## Files

Created: this note. No code, API, event, dependency or database change.
